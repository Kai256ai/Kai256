import contextlib
import io
import json
import unittest
from datetime import datetime, timedelta, timezone

import continuity_integrity as ci
from continuity_integrity import (
    ContinuityIntegrityAnalyzer,
    ContinuityIntegrityConfig,
    DeclarationRecord,
    EvidenceRecord,
    Signal,
    SignalCode,
    analyze_records,
    fingerprint,
)


def rec(eid, source="s", at="2026-12-01T10:00:00Z", content="same text", parents=(),
        *, kind="OBSERVED", origin=True, execution_ref=None, status=None, object_id=None):
    return EvidenceRecord(
        evidence_id=eid, source=source, medium="post", locator="test://" + eid,
        observed_at=at, content=content, parent_evidence_ids=tuple(parents),
        origin_declared=origin, kind=kind, execution_ref=execution_ref,
        status=status, object_id=object_id,
    )


def run(*records, declarations=(), **config):
    analyzer = ContinuityIntegrityAnalyzer(**config)
    for r in records:
        analyzer.add_record(r)
    for d in declarations:
        analyzer.add_declaration(d)
    return analyzer.analyze()


def codes(report):
    return [s["code"] for s in report["signals"]]


def find(report, code):
    return [s for s in report["signals"] if s["code"] == code]


class ValidationTests(unittest.TestCase):

    def test_timezone_is_required(self):
        with self.assertRaises(ValueError):
            rec("a", at="2026-12-01T10:00:00")

    def test_z_suffix_is_accepted_and_offsets_are_normalized(self):
        # K14: must work on Python 3.10 as well.
        zulu = rec("a", at="2026-12-01T10:00:00Z")
        offset = rec("b", at="2026-12-01T11:00:00+01:00")
        self.assertEqual(zulu.observed_at, "2026-12-01T10:00:00+00:00")
        self.assertEqual(offset.observed_at, "2026-12-01T10:00:00+00:00")

    def test_invalid_kind_is_rejected(self):
        # K16
        with self.assertRaises(ValueError):
            rec("a", kind="DELETED")

    def test_duplicate_parents_rejected(self):
        with self.assertRaises(ValueError):
            rec("a", parents=("p", "p"))

    def test_duplicate_evidence_id_rejected(self):
        a = ContinuityIntegrityAnalyzer()
        a.add_record(rec("a"))
        with self.assertRaises(ValueError):
            a.add_record(rec("a"))

    def test_declaration_fields_validated(self):
        with self.assertRaises(ValueError):
            DeclarationRecord("", "x", "COMPLETED")
        with self.assertRaises(ValueError):
            DeclarationRecord("d", "", "COMPLETED")
        with self.assertRaises(ValueError):
            DeclarationRecord("d", "x", "   ")

    def test_config_validation(self):
        with self.assertRaises(ValueError):
            ContinuityIntegrityConfig(rapid_repeat_minimum=1)
        with self.assertRaises(ValueError):
            ContinuityIntegrityConfig(rapid_window_seconds=-1)
        with self.assertRaises(TypeError):
            ContinuityIntegrityConfig(completion_statuses="DONE")

    def test_keyword_overrides_still_work(self):
        a = ContinuityIntegrityAnalyzer(rapid_window_seconds=5)
        self.assertEqual(a.config.rapid_window_seconds, 5)
        with self.assertRaises(TypeError):
            ContinuityIntegrityAnalyzer(no_such_option=1)

    def test_empty_content_is_allowed(self):
        self.assertIsNone(fingerprint("   "))
        rec("a", content="")

    def test_records_and_signals_are_hashable(self):
        # K17: no dict-in-hash failures.
        hash(rec("a"))
        hash(Signal(SignalCode.GRAPH_CYCLE, "a", ("a",), {"x": [1]}))


class OriginAndLineageTests(unittest.TestCase):

    def test_missing_origin_is_unknown_not_fake(self):
        report = run(rec("a", origin=False))
        self.assertIn("ORIGIN_NOT_RECORDED", codes(report))
        self.assertFalse(report["claim_allowed"])
        self.assertIn("UNKNOWN", find(report, "ORIGIN_NOT_RECORDED")[0]["details"]["note"])

    def test_origin_signal_can_be_disabled(self):
        report = run(rec("a", origin=False), emit_origin_not_recorded=False)
        self.assertNotIn("ORIGIN_NOT_RECORDED", codes(report))

    def test_missing_parent_is_lineage_gap(self):
        report = run(rec("b", parents=("missing",)))
        gap = find(report, "LINEAGE_GAP")[0]
        self.assertEqual(gap["details"]["missing_parent_ids"], ["missing"])

    def test_shared_upstream_is_one_signal_not_one_per_pair(self):
        # K5: three records, one declared root -> one signal.
        report = run(
            rec("a", source="root"),
            rec("b", source="c1", at="2026-12-01T10:02:00Z", parents=("a",)),
            rec("c", source="c2", at="2026-12-01T10:04:00Z", parents=("a",)),
        )
        shared = find(report, "SHARED_UPSTREAM_LINEAGE")
        self.assertEqual(len(shared), 1)
        self.assertEqual(shared[0]["subject_id"], "a")
        self.assertEqual(shared[0]["evidence_ids"], ["a", "b", "c"])
        self.assertEqual(shared[0]["details"]["member_count"], 3)

    def test_same_publisher_without_lineage_is_not_shared_upstream(self):
        report = run(
            rec("a", source="same", at="2026-12-01T10:00:00Z", content="x"),
            rec("b", source="same", at="2026-12-01T10:01:00Z", content="y"),
        )
        self.assertNotIn("SHARED_UPSTREAM_LINEAGE", codes(report))

    def test_identical_content_without_declared_lineage_is_not_corroboration(self):
        # Two unrelated records with identical text: no shared upstream, but the repetition
        # signal must say that no lineage was recorded (K8).
        report = run(
            rec("a", source="s1", at="2026-12-01T10:00:00Z"),
            rec("b", source="s2", at="2026-12-01T10:01:00Z"),
            rapid_repeat_minimum=2,
        )
        self.assertNotIn("SHARED_UPSTREAM_LINEAGE", codes(report))
        rapid = find(report, "RAPID_REPETITION")
        self.assertEqual(len(rapid), 1)
        self.assertEqual(rapid[0]["details"]["lineage_status"], "NO_LINEAGE_RECORDED")

    def test_repetition_with_shared_root_reports_it(self):
        report = run(
            rec("a", source="root"),
            rec("b", source="c1", at="2026-12-01T10:02:00Z", parents=("a",)),
            rec("c", source="c2", at="2026-12-01T10:04:00Z", parents=("a",)),
        )
        rapid = find(report, "RAPID_REPETITION")[0]
        self.assertEqual(rapid["details"]["lineage_status"], "SHARED_ROOT_DECLARED")
        self.assertEqual(rapid["details"]["common_root"], ["a"])

    def test_whitespace_and_case_do_not_change_fingerprint(self):
        report = run(
            rec("a", content="Hello  World"),
            rec("b", content="hello world", at="2026-12-01T10:01:00Z", parents=("a",)),
        )
        self.assertEqual(len(find(report, "SHARED_UPSTREAM_LINEAGE")), 1)


class LifecycleTests(unittest.TestCase):

    def test_short_observed_lifecycle(self):
        report = run(
            rec("a", at="2026-12-01T10:00:00Z", kind="PUBLISHED", object_id="p1"),
            rec("b", at="2026-12-01T10:20:00Z", kind="REMOVED", object_id="p1"),
        )
        self.assertIn("SHORT_OBSERVED_LIFECYCLE", codes(report))
        self.assertIn("EXPLICIT_REMOVAL", codes(report))

    def test_no_terminal_event_means_no_inference(self):
        report = run(rec("a", kind="PUBLISHED", object_id="p1"))
        self.assertNotIn("SHORT_OBSERVED_LIFECYCLE", codes(report))
        self.assertNotIn("EXPLICIT_REMOVAL", codes(report))

    def test_removal_before_publication_is_warning_not_signal(self):
        # K13 / negative duration.
        report = run(
            rec("a", at="2026-12-01T10:10:00Z", kind="PUBLISHED", object_id="p1"),
            rec("b", at="2026-12-01T10:00:00Z", kind="REMOVED", object_id="p1"),
        )
        self.assertNotIn("SHORT_OBSERVED_LIFECYCLE", codes(report))
        self.assertTrue(any("precede first publication" in w for w in report["warnings"]))

    def test_long_lifecycle_is_not_flagged_as_short(self):
        report = run(
            rec("a", at="2026-12-01T10:00:00Z", kind="PUBLISHED", object_id="p1"),
            rec("b", at="2026-12-02T10:00:00Z", kind="REMOVED", object_id="p1"),
        )
        self.assertNotIn("SHORT_OBSERVED_LIFECYCLE", codes(report))
        self.assertIn("EXPLICIT_REMOVAL", codes(report))


class ContentTests(unittest.TestCase):

    def test_revision_is_detected(self):
        report = run(
            rec("a", content="first version", object_id="p1"),
            rec("b", content="second version", at="2026-12-01T10:05:00Z", object_id="p1"),
        )
        self.assertIn("CONTENT_REVISION", codes(report))

    def test_clearing_content_is_detected(self):
        # K4 regression: text -> empty must not disappear.
        report = run(
            rec("a", content="text", object_id="p1"),
            rec("b", content="", at="2026-12-01T10:05:00Z", object_id="p1"),
        )
        self.assertIn("CONTENT_CLEARED", codes(report))
        self.assertNotIn("CONTENT_REVISION", codes(report))

    def test_clear_then_restore_compares_neighbours_only(self):
        report = run(
            rec("a", content="text one", object_id="p1"),
            rec("b", content="", at="2026-12-01T10:05:00Z", object_id="p1"),
            rec("c", content="text two", at="2026-12-01T10:10:00Z", object_id="p1"),
        )
        self.assertIn("CONTENT_CLEARED", codes(report))
        self.assertNotIn("CONTENT_REVISION", codes(report))

    def test_content_transitions_do_not_cross_objects(self):
        # K10 regression: records of different objects are never neighbours.
        report = run(
            rec("a", content="text", object_id="p1"),
            rec("b", content="", at="2026-12-01T10:05:00Z", object_id="p2"),
        )
        self.assertNotIn("CONTENT_CLEARED", codes(report))


class DeclarationTests(unittest.TestCase):

    def test_planned_without_execution_is_not_a_gap(self):
        # K6 regression.
        report = run(declarations=[DeclarationRecord("d", "x-1", "PLANNED")])
        self.assertNotIn("DECLARATION_WITHOUT_EXECUTION_TRACE", codes(report))

    def test_completed_without_execution_is_unobserved_trace(self):
        report = run(declarations=[DeclarationRecord("d", "x-1", "COMPLETED")])
        sig = find(report, "DECLARATION_WITHOUT_EXECUTION_TRACE")[0]
        self.assertEqual(sig["details"]["execution_status"], "UNOBSERVED")

    def test_status_comparison_is_normalised(self):
        # K7 regression: lowercase execution status matches uppercase declaration.
        report = run(
            rec("e", execution_ref="x-1", status="completed"),
            declarations=[DeclarationRecord("d", "x-1", "Completed")],
        )
        self.assertEqual(codes(report), [])

    def test_none_match_is_mismatch(self):
        report = run(
            rec("e", execution_ref="x-1", status="FAILED"),
            declarations=[DeclarationRecord("d", "x-1", "COMPLETED")],
        )
        sig = find(report, "EXECUTION_STATUS_MISMATCH")[0]
        self.assertEqual(sig["details"]["mismatch_kind"], "none_match")

    def test_mixed_statuses_are_partial_mismatch_not_silence(self):
        # K3 regression: COMPLETED + FAILED with declared COMPLETED must not be silent.
        report = run(
            rec("e1", execution_ref="x-1", status="COMPLETED"),
            rec("e2", execution_ref="x-1", status="FAILED", at="2026-12-01T10:01:00Z"),
            declarations=[DeclarationRecord("d", "x-1", "COMPLETED")],
        )
        self.assertIn("EXECUTION_STATUS_PARTIAL_MISMATCH", codes(report))
        self.assertNotIn("EXECUTION_STATUS_MISMATCH", codes(report))

    def test_partial_mismatch_can_be_disabled(self):
        report = run(
            rec("e1", execution_ref="x-1", status="COMPLETED"),
            rec("e2", execution_ref="x-1", status="FAILED", at="2026-12-01T10:01:00Z"),
            declarations=[DeclarationRecord("d", "x-1", "COMPLETED")],
            emit_partial_execution_mismatch=False,
        )
        self.assertNotIn("EXECUTION_STATUS_PARTIAL_MISMATCH", codes(report))

    def test_matching_status_is_silent(self):
        report = run(
            rec("e", execution_ref="x-1", status="COMPLETED"),
            declarations=[DeclarationRecord("d", "x-1", "COMPLETED")],
        )
        self.assertEqual(codes(report), [])

    def test_unknown_declaration_evidence_is_warning(self):
        report = run(declarations=[DeclarationRecord("d", "x-1", "COMPLETED", ("ghost",))])
        self.assertTrue(any("unknown evidence" in w for w in report["warnings"]))


class ChronologyTests(unittest.TestCase):

    def test_direct_timestamp_conflict(self):
        report = run(
            rec("p", at="2026-12-01T10:10:00Z"),
            rec("c", at="2026-12-01T10:00:00Z", parents=("p",)),
        )
        self.assertIn("TIMESTAMP_CONFLICT", codes(report))

    def test_transitive_timestamp_conflict_reports_hops(self):
        # K12 regression: grandparent later than child is detected.
        report = run(
            rec("g", at="2026-12-01T10:20:00Z"),
            rec("p", at="2026-12-01T10:10:00Z", parents=("g",)),
            rec("c", at="2026-12-01T10:00:00Z", parents=("p",)),
        )
        conflicts = find(report, "TIMESTAMP_CONFLICT")
        self.assertTrue(any(
            s["subject_id"] == "c" and s["details"]["hops"] == 2 for s in conflicts
        ))


class CycleTests(unittest.TestCase):

    def test_three_cycle_reported_once_with_sorted_members(self):
        report = run(
            rec("a", parents=("c",)),
            rec("b", at="2026-12-01T10:01:00Z", parents=("a",)),
            rec("c", at="2026-12-01T10:02:00Z", parents=("b",)),
        )
        cycles = find(report, "GRAPH_CYCLE")
        self.assertEqual(len(cycles), 1)
        self.assertEqual(cycles[0]["details"]["cycle_members"], ["a", "b", "c"])

    def test_self_loop_is_a_cycle(self):
        report = run(rec("a", parents=("a",)))
        cycles = find(report, "GRAPH_CYCLE")
        self.assertEqual(len(cycles), 1)
        self.assertEqual(cycles[0]["details"]["cycle_members"], ["a"])

    def test_cycle_does_not_break_other_checks(self):
        report = run(
            rec("a", parents=("b",)),
            rec("b", parents=("a",), at="2026-12-01T10:01:00Z"),
            rec("c", parents=("missing",), at="2026-12-01T10:02:00Z"),
        )
        self.assertIn("GRAPH_CYCLE", codes(report))
        self.assertIn("LINEAGE_GAP", codes(report))


class DeterminismAndScaleTests(unittest.TestCase):

    def test_repeat_analysis_is_identical(self):
        a = ContinuityIntegrityAnalyzer()
        a.add_record(rec("a"))
        self.assertEqual(a.to_json(), a.to_json())

    def test_insertion_order_does_not_change_output(self):
        records = [
            rec("a", source="root"),
            rec("b", source="c1", at="2026-12-01T10:02:00Z", parents=("a",)),
            rec("c", source="c2", at="2026-12-01T10:04:00Z", parents=("a",)),
        ]
        forward = ContinuityIntegrityAnalyzer()
        backward = ContinuityIntegrityAnalyzer()
        for r in records:
            forward.add_record(r)
        for r in reversed(records):
            backward.add_record(r)
        self.assertEqual(forward.to_json(), backward.to_json())

    def test_json_is_strict_and_declares_no_claim(self):
        report = json.loads(ContinuityIntegrityAnalyzer().to_json())
        self.assertFalse(report["claim_allowed"])
        self.assertEqual(report["schema"], ci.SCHEMA)

    def test_long_chain_does_not_hit_recursion_limit(self):
        # Iterative lineage, chronology and SCC on a 1200-record chain.
        base = datetime(2026, 12, 1, tzinfo=timezone.utc)
        records = []
        for i in range(1200):
            parents = (f"n{i - 1}",) if i else ()
            records.append(rec(
                f"n{i}",
                at=(base + timedelta(seconds=i)).isoformat(),
                content=f"chunk {i}",
                parents=parents,
            ))
        report = run(*records)
        self.assertEqual(report["records_analyzed"], 1200)
        self.assertEqual(report["signal_count"], 0)

    def test_convenience_function_accepts_config(self):
        report = analyze_records(
            [rec("a")],
            config=ContinuityIntegrityConfig(rapid_repeat_minimum=2),
        )
        self.assertEqual(report["config"]["rapid_repeat_minimum"], 2)

    def test_demo_runs_and_reports_one_shared_signal(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            ci.demo()
        report = json.loads(out.getvalue())
        shared = [s for s in report["signals"] if s["code"] == "SHARED_UPSTREAM_LINEAGE"]
        self.assertEqual(len(shared), 1)


class ConsolidationRegressionTests(unittest.TestCase):
    def test_republication_creates_separate_lifecycle_episodes(self):
        report = run(
            rec("p1", at="2026-12-01T10:00:00Z", kind="PUBLISHED", object_id="obj"),
            rec("r1", at="2026-12-01T10:10:00Z", kind="REMOVED", object_id="obj"),
            rec("p2", at="2026-12-01T11:00:00Z", kind="PUBLISHED", object_id="obj"),
            rec("r2", at="2026-12-01T11:20:00Z", kind="REMOVED", object_id="obj"),
        )
        short = find(report, "SHORT_OBSERVED_LIFECYCLE")
        self.assertEqual(len(short), 2)
        self.assertEqual({s["details"]["episode_index"] for s in short}, {1, 2})
        self.assertEqual(
            {tuple(s["evidence_ids"]) for s in short},
            {("p1", "r1"), ("p2", "r2")},
        )

    def test_multiple_publications_before_removal_stay_in_one_episode(self):
        report = run(
            rec("p1", at="2026-12-01T10:00:00Z", kind="PUBLISHED", object_id="obj"),
            rec("p2", at="2026-12-01T10:05:00Z", kind="PUBLISHED", object_id="obj"),
            rec("r1", at="2026-12-01T10:10:00Z", kind="REMOVED", object_id="obj"),
        )
        short = find(report, "SHORT_OBSERVED_LIFECYCLE")
        self.assertEqual(len(short), 1)
        self.assertEqual(short[0]["details"]["publication_ids"], ["p1", "p2"])
        self.assertEqual(set(short[0]["evidence_ids"]), {"p1", "p2", "r1"})

    def test_unpaired_removal_is_warning_not_lifecycle(self):
        report = run(
            rec("r1", at="2026-12-01T10:00:00Z", kind="REMOVED", object_id="obj"),
        )
        self.assertIn("EXPLICIT_REMOVAL", codes(report))
        self.assertNotIn("SHORT_OBSERVED_LIFECYCLE", codes(report))
        self.assertTrue(any("no preceding" in w for w in report["warnings"]))

    def test_overlapping_rapid_windows_are_both_preserved(self):
        report = run(
            rec("a", at="2026-12-01T10:00:00Z", content="same"),
            rec("b", at="2026-12-01T10:09:00Z", content="same"),
            rec("c", at="2026-12-01T10:18:00Z", content="same"),
            rec("d", at="2026-12-01T10:27:00Z", content="same"),
            rapid_window_seconds=1200,
            rapid_repeat_minimum=3,
        )
        clusters = find(report, "RAPID_REPETITION")
        self.assertEqual(len(clusters), 2)
        self.assertEqual(
            {tuple(s["evidence_ids"]) for s in clusters},
            {("a", "b", "c"), ("b", "c", "d")},
        )

    def test_real_record_id_cannot_collide_with_unresolved_root_label(self):
        # A real root named "unresolved:ghost" must remain distinct from
        # a missing parent named "ghost".
        report = run(
            rec("unresolved:ghost", content="same"),
            rec("child", content="same", parents=("ghost",),
                at="2026-12-01T10:01:00Z"),
            rapid_repeat_minimum=2,
        )
        shared = find(report, "SHARED_UPSTREAM_LINEAGE")
        self.assertEqual(len(shared), 0)

    def test_distinct_source_labels_do_not_claim_independence(self):
        report = run(
            rec("a", source="publisher-A", content="same"),
            rec("b", source="publisher-B", content="same",
                at="2026-12-01T10:01:00Z"),
            rapid_repeat_minimum=2,
        )
        rapid = find(report, "RAPID_REPETITION")[0]
        self.assertIn("NO_LINEAGE_RECORDED", rapid["details"]["lineage_status"])
        self.assertIn("establishes independence", rapid["details"]["note"])


    def test_shared_missing_parent_is_not_reported_as_known_shared_root(self):
        report = run(
            rec("a", content="same", parents=("ghost",)),
            rec("b", content="same", parents=("ghost",),
                at="2026-12-01T10:01:00Z"),
            rapid_repeat_minimum=2,
        )
        self.assertNotIn("SHARED_UPSTREAM_LINEAGE", codes(report))
        rapid = find(report, "RAPID_REPETITION")[0]
        self.assertEqual(rapid["details"]["lineage_status"], "PARTIAL_LINEAGE_RECORDED")
        self.assertEqual(rapid["details"]["common_root"], [])
        self.assertEqual(rapid["details"]["shared_unresolved_parent_ids"], ["ghost"])


class DeclarationContextTests(unittest.TestCase):
    def test_planned_without_execution_remains_visible_without_alarm(self):
        report = run(
            declarations=[DeclarationRecord("d-plan", "task-plan", "PLANNED")]
        )
        self.assertNotIn("DECLARATION_WITHOUT_EXECUTION_TRACE", codes(report))
        context = report["declaration_context"][0]
        self.assertEqual(context["declared_status"], "PLANNED")
        self.assertEqual(context["execution_trace_status"], "NO_EXECUTION_RECORD")
        self.assertEqual(context["comparison_status"], "NOT_COMPARABLE")
        self.assertEqual(context["epistemic_status"], "OBSERVATION")

    def test_cancelled_without_execution_remains_visible_without_alarm(self):
        report = run(
            declarations=[DeclarationRecord("d-cancel", "task-cancel", "CANCELLED")]
        )
        self.assertNotIn("DECLARATION_WITHOUT_EXECUTION_TRACE", codes(report))
        self.assertEqual(
            report["declaration_context"][0]["execution_trace_status"],
            "NO_EXECUTION_RECORD",
        )

    def test_completed_without_trace_is_both_context_and_signal(self):
        report = run(
            declarations=[DeclarationRecord("d-done", "task-done", "COMPLETED")]
        )
        self.assertIn("DECLARATION_WITHOUT_EXECUTION_TRACE", codes(report))
        context = report["declaration_context"][0]
        self.assertEqual(context["comparison_status"], "NOT_COMPARABLE")
        self.assertEqual(context["execution_trace_status"], "NO_EXECUTION_RECORD")

    def test_partial_status_context_matches_partial_mismatch_signal(self):
        report = run(
            rec("e1", execution_ref="task-x", status="COMPLETED"),
            rec("e2", execution_ref="task-x", status="FAILED",
                at="2026-12-01T10:01:00Z"),
            declarations=[DeclarationRecord("d-x", "task-x", "COMPLETED")],
        )
        context = report["declaration_context"][0]
        self.assertEqual(context["comparison_status"], "PARTIAL_MISMATCH")
        self.assertEqual(context["observed_statuses"], ["COMPLETED", "FAILED"])
        self.assertIn("EXECUTION_STATUS_PARTIAL_MISMATCH", codes(report))


if __name__ == "__main__":
    unittest.main(verbosity=2)