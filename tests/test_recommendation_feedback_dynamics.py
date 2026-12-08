import unittest

from recommendation_feedback_dynamics import (
    EventKind,
    FeedEvent,
    RecommendationFeedbackAnalyzer,
    analyze_feed_loop,
)


class RecommendationFeedbackDynamicsTests(unittest.TestCase):
    def sample_loop(self):
        return [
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

    def test_detects_observed_closed_feedback_loop(self):
        report = analyze_feed_loop(self.sample_loop())
        self.assertEqual(report["feedback"]["observed_closed_loops"], 1)
        self.assertEqual(report["counts"]["recommendations_with_impression"], 1)
        self.assertEqual(report["counts"]["impressions_with_engagement"], 1)

    def test_rates_are_bounded_fractions_not_event_multipliers(self):
        events = self.sample_loop() + [
            FeedEvent("i2", "2026-12-08T10:00:03Z", EventKind.IMPRESSION,
                      "item-A", recommendation_id="rec-1", actor_key="anon-1", position=2),
            FeedEvent("e2", "2026-12-08T10:00:09Z", EventKind.ENGAGEMENT,
                      "item-A", recommendation_id="rec-1", actor_key="anon-1",
                      engagement_type="share"),
        ]
        rates = analyze_feed_loop(events)["rates"]
        self.assertEqual(rates["recommendation_to_impression"], 1.0)
        self.assertEqual(rates["impression_to_engagement"], 1.0)

    def test_repeated_exposure_uses_only_pseudonymous_actor_key(self):
        events = self.sample_loop() + [
            FeedEvent("i2", "2026-12-08T10:02:00Z", EventKind.IMPRESSION,
                      "item-A", recommendation_id="rec-2", actor_key="anon-1", position=1),
        ]
        report = analyze_feed_loop(events)
        self.assertEqual(report["feedback"]["repeated_actor_item_pairs"], 1)
        self.assertEqual(report["counts"]["unique_pseudonymous_actors"], 1)

    def test_unknown_parent_is_reported_as_data_gap(self):
        event = FeedEvent(
            "i1", "2026-12-08T10:00:00Z", EventKind.IMPRESSION,
            "item-A", recommendation_id="rec-unknown",
            parent_event_ids=("missing-event",),
        )
        report = analyze_feed_loop([event])
        self.assertEqual(report["data_quality"]["missing_parent_event_ids"], ["missing-event"])

    def test_rejects_duplicate_event_and_recommendation_ids(self):
        events = self.sample_loop()
        duplicate_event = events + [events[0]]
        with self.assertRaisesRegex(ValueError, "duplicate event_id"):
            RecommendationFeedbackAnalyzer().analyze(duplicate_event)

        duplicate_rec = events + [
            FeedEvent("r3", "2026-12-08T10:02:00Z", EventKind.RECOMMENDATION,
                      "item-A", recommendation_id="rec-1")
        ]
        with self.assertRaisesRegex(ValueError, "duplicate recommendation_id"):
            RecommendationFeedbackAnalyzer().analyze(duplicate_rec)

    def test_empty_input_returns_unknown_rates_not_zero_claims(self):
        report = analyze_feed_loop([])
        self.assertIsNone(report["rates"]["recommendation_to_impression"])
        self.assertIsNone(report["rates"]["impression_to_engagement"])
        self.assertEqual(report["scope"]["event_count"], 0)


if __name__ == "__main__":
    unittest.main()
