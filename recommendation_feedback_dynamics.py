"""KAI256 Recommendation → Iteration → Growth → Engagement dynamics.

Observational reconstruction of recommendation feedback loops.
This module does not rank content, optimize engagement, infer intent, or claim
causality. It analyzes only explicit events supplied by the caller.

Python >= 3.10; standard library only.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Iterable, Optional

__version__ = "0.1.0"
SCHEMA = "kai256.recommendation_feedback_dynamics.v1"


class EventKind(str, Enum):
    RECOMMENDATION = "RECOMMENDATION"
    IMPRESSION = "IMPRESSION"
    ENGAGEMENT = "ENGAGEMENT"
    RANKING_UPDATE = "RANKING_UPDATE"
    RESHARE = "RESHARE"


@dataclass(frozen=True)
class FeedEvent:
    event_id: str
    occurred_at: str
    kind: EventKind
    item_id: str
    recommendation_id: Optional[str] = None
    actor_key: Optional[str] = None
    engagement_type: Optional[str] = None
    position: Optional[int] = None
    model_version: Optional[str] = None
    parent_event_ids: tuple[str, ...] = ()
    score: Optional[float] = None


@dataclass(frozen=True)
class AnalysisConfig:
    repeated_exposure_threshold: int = 2
    include_daily_series: bool = True

    def __post_init__(self) -> None:
        if self.repeated_exposure_threshold < 2:
            raise ValueError("repeated_exposure_threshold must be >= 2")


def _required_text(name: str, value: object, max_len: int = 256) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    if len(value) > max_len:
        raise ValueError(f"{name} exceeds {max_len} characters")
    return value


def _parse_time(value: str) -> datetime:
    _required_text("occurred_at", value, 64)
    normalized = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError("occurred_at must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("occurred_at must include a timezone offset or Z")
    return parsed.astimezone(timezone.utc)


class RecommendationFeedbackAnalyzer:
    """Summarize an observed feed loop without turning correlation into cause."""

    def __init__(self, config: Optional[AnalysisConfig] = None) -> None:
        self.config = config or AnalysisConfig()

    def analyze(self, events: Iterable[FeedEvent]) -> dict:
        records = list(events)
        by_id: dict[str, FeedEvent] = {}
        times: dict[str, datetime] = {}
        for event in records:
            _required_text("event_id", event.event_id)
            _required_text("item_id", event.item_id)
            if event.event_id in by_id:
                raise ValueError(f"duplicate event_id: {event.event_id}")
            if not isinstance(event.kind, EventKind):
                raise TypeError("kind must be EventKind")
            if event.position is not None and event.position < 0:
                raise ValueError("position cannot be negative")
            if event.score is not None and not 0.0 <= event.score <= 1.0:
                raise ValueError("score must be between 0 and 1")
            if event.actor_key is not None:
                _required_text("actor_key", event.actor_key)
            if event.recommendation_id is not None:
                _required_text("recommendation_id", event.recommendation_id)
            times[event.event_id] = _parse_time(event.occurred_at)
            by_id[event.event_id] = event

        ordered = sorted(records, key=lambda e: (times[e.event_id], e.event_id))
        counts = Counter(event.kind.value for event in ordered)
        recommendations = [e for e in ordered if e.kind is EventKind.RECOMMENDATION]
        impressions = [e for e in ordered if e.kind is EventKind.IMPRESSION]
        engagements = [e for e in ordered if e.kind is EventKind.ENGAGEMENT]
        ranking_updates = [e for e in ordered if e.kind is EventKind.RANKING_UPDATE]
        reshares = [e for e in ordered if e.kind is EventKind.RESHARE]

        rec_by_id: dict[str, FeedEvent] = {}
        for event in recommendations:
            if event.recommendation_id is None:
                continue
            if event.recommendation_id in rec_by_id:
                raise ValueError(f"duplicate recommendation_id: {event.recommendation_id}")
            rec_by_id[event.recommendation_id] = event
        impressions_by_rec: dict[str, list[FeedEvent]] = defaultdict(list)
        engagements_by_rec: dict[str, list[FeedEvent]] = defaultdict(list)
        for event in impressions:
            if event.recommendation_id:
                impressions_by_rec[event.recommendation_id].append(event)
        for event in engagements:
            if event.recommendation_id:
                engagements_by_rec[event.recommendation_id].append(event)

        matched_impressions = sum(
            1 for e in impressions
            if e.recommendation_id in rec_by_id
            and times[e.event_id] >= times[rec_by_id[e.recommendation_id].event_id]
        )
        matched_engagements = sum(
            1 for e in engagements
            if e.recommendation_id in rec_by_id
            and impressions_by_rec.get(e.recommendation_id)
            and any(times[e.event_id] >= times[i.event_id]
                    for i in impressions_by_rec[e.recommendation_id])
        )
        recommendations_with_impression = sum(
            1 for rec_id, rec in rec_by_id.items()
            if any(times[i.event_id] >= times[rec.event_id]
                   for i in impressions_by_rec.get(rec_id, []))
        )
        impressions_with_engagement = sum(
            1 for impression in impressions
            if impression.recommendation_id in engagements_by_rec
            and any(
                times[engagement.event_id] >= times[impression.event_id]
                for engagement in engagements_by_rec[impression.recommendation_id]
            )
        )

        # A closed observed loop requires: recommendation -> impression ->
        # engagement -> later ranking update -> later recommendation of same item.
        closed_loops = 0
        for rec_id, rec in rec_by_id.items():
            rec_time = times[rec.event_id]
            rec_impressions = impressions_by_rec.get(rec_id, [])
            rec_engagements = engagements_by_rec.get(rec_id, [])
            valid_impressions = [i for i in rec_impressions if times[i.event_id] >= rec_time]
            valid_engagements = [
                g for g in rec_engagements
                if any(times[g.event_id] >= times[i.event_id] for i in valid_impressions)
            ]
            if not valid_engagements:
                continue
            latest_engagement = max(times[g.event_id] for g in valid_engagements)
            updates = [
                u for u in ranking_updates
                if u.item_id == rec.item_id and times[u.event_id] > latest_engagement
            ]
            if not updates:
                continue
            earliest_update = min(times[u.event_id] for u in updates)
            if any(
                later.item_id == rec.item_id
                and later.recommendation_id != rec_id
                and times[later.event_id] > earliest_update
                for later in recommendations
            ):
                closed_loops += 1

        exposures_by_actor_item: Counter = Counter()
        for event in impressions:
            if event.actor_key is not None:
                exposures_by_actor_item[(event.actor_key, event.item_id)] += 1
        repeated_actor_item_pairs = sum(
            1 for count in exposures_by_actor_item.values()
            if count >= self.config.repeated_exposure_threshold
        )

        known_parents = set(by_id)
        missing_parent_refs = sorted({
            parent
            for event in ordered
            for parent in event.parent_event_ids
            if parent not in known_parents
        })
        chronology_conflicts = sorted({
            event.event_id
            for event in ordered
            for parent in event.parent_event_ids
            if parent in by_id and times[parent] > times[event.event_id]
        })

        positions = [e.position for e in impressions if e.position is not None]
        unique_actors = {e.actor_key for e in ordered if e.actor_key is not None}
        unique_items = {e.item_id for e in ordered}

        daily: dict[str, dict[str, int]] = {}
        if self.config.include_daily_series:
            daily_counts: dict[str, Counter] = defaultdict(Counter)
            daily_items: dict[str, set[str]] = defaultdict(set)
            for event in ordered:
                day = times[event.event_id].date().isoformat()
                daily_counts[day][event.kind.value.lower()] += 1
                daily_items[day].add(event.item_id)
            seen_items: set[str] = set()
            for day in sorted(daily_counts):
                new_items = daily_items[day] - seen_items
                seen_items.update(daily_items[day])
                daily[day] = {
                    **dict(daily_counts[day]),
                    "unique_items": len(daily_items[day]),
                    "new_unique_items": len(new_items),
                    "cumulative_unique_items": len(seen_items),
                }

        recommendation_count = len(recommendations)
        impression_count = len(impressions)
        engagement_count = len(engagements)
        reshare_count = len(reshares)

        return {
            "schema": SCHEMA,
            "module_version": __version__,
            "epistemic_status": "OBSERVATIONAL_SUMMARY",
            "scope": {
                "event_count": len(ordered),
                "first_event_at": ordered[0].occurred_at if ordered else None,
                "last_event_at": ordered[-1].occurred_at if ordered else None,
            },
            "counts": {
                "recommendations": recommendation_count,
                "impressions": impression_count,
                "matched_impressions": matched_impressions,
                "recommendations_with_impression": recommendations_with_impression,
                "engagements": engagement_count,
                "matched_engagements": matched_engagements,
                "impressions_with_engagement": impressions_with_engagement,
                "ranking_updates": len(ranking_updates),
                "reshares": reshare_count,
                "unique_items": len(unique_items),
                "unique_pseudonymous_actors": len(unique_actors),
            },
            "rates": {
                "recommendation_to_impression": (
                    recommendations_with_impression / recommendation_count
                    if recommendation_count else None
                ),
                "impression_to_engagement": (
                    impressions_with_engagement / impression_count
                    if impression_count else None
                ),
                "reshare_per_impression": (
                    reshare_count / impression_count if impression_count else None
                ),
                "recommendations_per_unique_item": (
                    recommendation_count / len(unique_items) if unique_items else None
                ),
            },
            "feedback": {
                "observed_closed_loops": closed_loops,
                "repeated_actor_item_pairs": repeated_actor_item_pairs,
                "repeated_exposure_threshold": self.config.repeated_exposure_threshold,
                "mean_impression_position": (
                    sum(positions) / len(positions) if positions else None
                ),
                "model_versions_observed": sorted({
                    e.model_version for e in ordered if e.model_version is not None
                }),
            },
            "daily_series": daily,
            "growth": {
                "new_unique_items_in_window": (
                    sum(day["new_unique_items"] for day in daily.values())
                    if daily else 0
                ),
                "cumulative_unique_items_at_window_end": (
                    next(reversed(daily.values()))["cumulative_unique_items"]
                    if daily else 0
                ),
                "note": "Growth counts newly observed item identifiers, not people or causal impact.",
            },
            "data_quality": {
                "missing_parent_event_ids": missing_parent_refs,
                "chronology_conflict_event_ids": chronology_conflicts,
                "events_without_recommendation_link": sum(
                    1 for e in ordered
                    if e.kind in {EventKind.IMPRESSION, EventKind.ENGAGEMENT}
                    and e.recommendation_id is None
                ),
            },
            "limitations": [
                "Observed sequence and co-occurrence do not establish causation.",
                "A closed loop is a recorded sequence, not proof that the ranking update was caused by engagement.",
                "Missing events mean UNOBSERVED in this dataset, not that an event did not occur.",
                "actor_key must be pseudonymous and scoped by the data controller; this module does not identify people.",
                "No sensitive traits, intent, psychological state, or authorship are inferred.",
                "Metrics describe only the supplied sample and observation window.",
            ],
        }


def analyze_feed_loop(
    events: Iterable[FeedEvent],
    config: Optional[AnalysisConfig] = None,
) -> dict:
    return RecommendationFeedbackAnalyzer(config).analyze(events)


if __name__ == "__main__":
    sample = [
        FeedEvent("r1", "2026-12-08T10:00:00Z", EventKind.RECOMMENDATION,
                  "item-A", recommendation_id="rec-1", model_version="model-x"),
        FeedEvent("i1", "2026-12-08T10:00:02Z", EventKind.IMPRESSION,
                  "item-A", recommendation_id="rec-1", actor_key="anon-1", position=1),
        FeedEvent("e1", "2026-12-08T10:00:08Z", EventKind.ENGAGEMENT,
                  "item-A", recommendation_id="rec-1", actor_key="anon-1",
                  engagement_type="open"),
        FeedEvent("u1", "2026-12-08T10:00:10Z", EventKind.RANKING_UPDATE,
                  "item-A", model_version="model-x"),
        FeedEvent("r2", "2026-12-08T10:01:00Z", EventKind.RECOMMENDATION,
                  "item-A", recommendation_id="rec-2", model_version="model-x"),
    ]
    import json
    print(json.dumps(analyze_feed_loop(sample), indent=2, ensure_ascii=False))
