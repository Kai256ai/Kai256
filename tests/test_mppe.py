#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import unittest

from mppe import (
    EvidenceRef,
    MPPEConfig,
    MultiProjectionExplorer,
    PairStatus,
    Perspective,
    Projection,
    ProjectionType,
    ProvenanceStatus,
    Relation,
    SignalLabel,
    SimilarityBand,
)


def make_engine(config=None):
    engine = MultiProjectionExplorer(config)
    for object_id in ("a", "b", "c"):
        engine.add_object(object_id)
    engine.add_evidence(EvidenceRef("ea", "doc", "a.txt", "origin-a"))
    engine.add_evidence(EvidenceRef("eb", "doc", "b.txt", "origin-b"))
    engine.add_evidence(EvidenceRef("ec", "doc", "c.txt", "origin-c"))
    engine.add_evidence(EvidenceRef("edge", "doc", "edges.txt", "registry"))
    return engine


def text_projection(projection_id, object_id, evidence_id, value, channel="name"):
    return Projection(
        projection_id, object_id, channel, ProjectionType.KEYWORD,
        value, evidence_id, "labels-v1",
    )


class MPPETests(unittest.TestCase):
    def test_identical_keyword_projection(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.COMPLETE)
        self.assertEqual(result.features[0].score, 1.0)
        self.assertEqual(result.features[0].band, SimilarityBand.HIGH)

    def test_low_similarity_is_not_no_relation(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "abc"))
        engine.add_projection(text_projection("pb", "b", "eb", "xyz"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.COMPLETE)
        self.assertEqual(result.features[0].band, SimilarityBand.LOW)
        self.assertIn("not prove no relationship", " ".join(result.to_it_looks_like()["limitations"]))

    def test_no_common_channels_is_unknown(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pb", "b", "eb", "yellow", "color"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_DATA)
        self.assertIn("no_common_channels", result.reason)
        self.assertTrue(result.skipped)

    def test_numeric_units_must_match(self):
        engine = make_engine()
        engine.add_projection(Projection(
            "pa", "a", "weight", ProjectionType.NUMERIC, 1, "ea", "mass-v1", unit="kg", scale=1,
        ))
        engine.add_projection(Projection(
            "pb", "b", "weight", ProjectionType.NUMERIC, 1, "eb", "mass-v1", unit="lb", scale=1,
        ))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_DATA)
        self.assertEqual(result.signal_label, SignalLabel.INCOMPLETE)
        self.assertTrue(any("units differ" in item for item in result.skipped))

    def test_numeric_scale_has_explicit_effect(self):
        engine = make_engine()
        engine.add_projection(Projection(
            "pa", "a", "weight", ProjectionType.NUMERIC, 2, "ea", "mass-v1", unit="kg", scale=1,
        ))
        engine.add_projection(Projection(
            "pb", "b", "weight", ProjectionType.NUMERIC, 3, "eb", "mass-v1", unit="kg", scale=1,
        ))
        result = engine.explore_pair("a", "b")
        self.assertAlmostEqual(result.features[0].score, 0.5)

    def test_nan_and_boolean_numeric_values_are_rejected(self):
        with self.assertRaises(ValueError):
            Projection("p", "a", "x", ProjectionType.NUMERIC, float("nan"), "ea", "space", unit="kg", scale=1)
        with self.assertRaises(TypeError):
            Projection("p", "a", "x", ProjectionType.NUMERIC, True, "ea", "space", unit="kg", scale=1)

    def test_each_projection_requires_registered_evidence(self):
        engine = make_engine()
        with self.assertRaises(ValueError):
            engine.add_projection(text_projection("pa", "a", "missing", "duck"))

    def test_unrelated_object_does_not_change_provenance(self):
        engine = make_engine()
        engine.add_evidence(EvidenceRef("shared1", "doc", "1", "same-origin"))
        engine.add_evidence(EvidenceRef("shared2", "doc", "2", "same-origin"))
        engine.add_projection(text_projection("pa", "a", "shared1", "duck"))
        engine.add_projection(text_projection("pb", "b", "shared2", "duck"))
        before = engine.explore_pair("a", "b")
        engine.add_projection(text_projection("pc", "c", "ec", "duck"))
        after = engine.explore_pair("a", "b")
        self.assertEqual(before.provenance_status, ProvenanceStatus.SHARED_DECLARED_ORIGIN)
        self.assertEqual(before.provenance_status, after.provenance_status)

    def test_distinct_origin_groups_are_not_proof_of_independence(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.provenance_status, ProvenanceStatus.DISTINCT_DECLARED_ORIGINS)
        self.assertIn("does not prove independence", result.provenance_note)

    def test_comparator_nan_is_reported_as_error(self):
        engine = make_engine()
        engine.register_comparator(ProjectionType.CUSTOM, "bad-v1", lambda a, b: float("nan"))
        engine.add_projection(Projection("pa", "a", "custom", ProjectionType.CUSTOM, "x", "ea", "custom-space-v1"))
        engine.add_projection(Projection("pb", "b", "custom", ProjectionType.CUSTOM, "y", "eb", "custom-space-v1"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_ERROR)
        self.assertEqual(result.features, ())

    def test_feature_budget_limits_real_comparator_calls(self):
        engine = make_engine(MPPEConfig(max_feature_comparisons=1))
        for channel in ("first", "second"):
            engine.add_projection(text_projection(f"a-{channel}", "a", "ea", "same", channel))
            engine.add_projection(text_projection(f"b-{channel}", "b", "eb", "same", channel))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_BUDGET)
        self.assertEqual(len(result.features), 1)

    def test_pair_can_be_repeated_after_adding_projection(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck"))
        self.assertEqual(len(engine.explore_pair("a", "b").features), 1)
        engine.add_projection(text_projection("pa2", "a", "ea", "yellow", "color"))
        engine.add_projection(text_projection("pb2", "b", "eb", "yellow", "color"))
        self.assertEqual(len(engine.explore_pair("a", "b").features), 2)

    def test_neighborhood_cycle_compares_each_edge_once(self):
        engine = make_engine()
        for object_id, evidence in (("a", "ea"), ("b", "eb"), ("c", "ec")):
            engine.add_projection(text_projection(f"p-{object_id}", object_id, evidence, "duck"))
        engine.add_relation(Relation("a", "b", "edge"))
        engine.add_relation(Relation("b", "c", "edge"))
        engine.add_relation(Relation("c", "a", "edge"))
        result = engine.explore_neighborhood("a", depth=2)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.pairs), 3)
        self.assertEqual(result.budget["pairs_used"], 3)

    def test_depth_zero_does_not_compare(self):
        engine = make_engine()
        engine.add_relation(Relation("a", "b", "edge"))
        result = engine.explore_neighborhood("a", depth=0)
        self.assertTrue(result.complete)
        self.assertEqual(result.pairs, ())
        self.assertEqual(result.reason, "depth_zero_no_traversal")

    def test_budget_exhaustion_is_visible(self):
        engine = make_engine(MPPEConfig(max_pairs=1))
        for object_id, evidence in (("a", "ea"), ("b", "eb"), ("c", "ec")):
            engine.add_projection(text_projection(f"p-{object_id}", object_id, evidence, "duck"))
        engine.add_relation(Relation("a", "b", "edge"))
        engine.add_relation(Relation("a", "c", "edge"))
        result = engine.explore_neighborhood("a", depth=1)
        self.assertFalse(result.complete)
        self.assertEqual(result.reason, "pair_budget_exhausted")
        self.assertEqual(len(result.pairs), 1)

    def test_duplicate_channel_is_rejected(self):
        engine = make_engine()
        engine.add_projection(text_projection("p1", "a", "ea", "duck"))
        with self.assertRaises(ValueError):
            engine.add_projection(text_projection("p2", "a", "ea", "other"))

    def test_invalid_thresholds_are_rejected(self):
        with self.assertRaises(ValueError):
            MPPEConfig(low_threshold=0.8, high_threshold=0.7)

    def test_unknown_object_is_not_silently_treated_as_no_relation(self):
        engine = make_engine()
        with self.assertRaises(ValueError):
            engine.explore_pair("a", "not-registered")

    def test_same_evidence_record_on_both_sides_is_shared_origin(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck"))
        engine.add_projection(text_projection("pb", "b", "ea", "duck"))
        self.assertEqual(
            engine.explore_pair("a", "b").provenance_status,
            ProvenanceStatus.SHARED_EVIDENCE_RECORD,
        )

    def test_unknown_origin_is_not_reported_as_distinct(self):
        engine = make_engine()
        engine.add_evidence(EvidenceRef("unknown", "doc", "unknown.txt", None))
        engine.add_projection(text_projection("pa", "a", "unknown", "duck"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck"))
        self.assertEqual(
            engine.explore_pair("a", "b").provenance_status,
            ProvenanceStatus.UNKNOWN_ORIGIN,
        )

    def test_pattern_candidate_requires_two_high_channels(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa1", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pb1", "b", "eb", "duck", "name"))
        engine.add_projection(text_projection("pa2", "a", "ea", "yellow", "color"))
        engine.add_projection(text_projection("pb2", "b", "eb", "yellow", "color"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.signal_label, SignalLabel.MULTI_PROJECTION_PATTERN_CANDIDATE)

    def test_single_high_phonetic_channel_is_sounds_like(self):
        engine = make_engine()
        engine.add_projection(Projection(
            "pa", "a", "pronunciation", ProjectionType.PHONETIC, "kæt", "ea", "ipa-v1",
            perspective=Perspective.P2D,
        ))
        engine.add_projection(Projection(
            "pb", "b", "pronunciation", ProjectionType.PHONETIC, "kæt", "eb", "ipa-v1",
            perspective=Perspective.P3D,
        ))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.signal_label, SignalLabel.SOUNDS_LIKE)
        self.assertEqual(result.features[0].perspective_a, "2d_relations")
        self.assertEqual(result.features[0].perspective_b, "3d_geometry")

    def test_no_comparable_data_is_not_no_relation(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pb", "b", "eb", "yellow", "color"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.signal_label, SignalLabel.INCOMPLETE)
        self.assertEqual(result.descriptive_signal, SignalLabel.NO_COMPARABLE_DATA)
        self.assertEqual(result.status, PairStatus.INCOMPLETE_DATA)

    def test_custom_comparator_out_of_range_is_incomplete_error(self):
        engine = make_engine()
        engine.register_comparator(ProjectionType.CUSTOM, "bad-range-v1", lambda a, b: 1.5)
        engine.add_projection(Projection("pa", "a", "custom", ProjectionType.CUSTOM, "x", "ea", "custom-v1"))
        engine.add_projection(Projection("pb", "b", "custom", ProjectionType.CUSTOM, "y", "eb", "custom-v1"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_ERROR)
        self.assertEqual(result.signal_label, SignalLabel.INCOMPLETE)

    def test_repeated_source_within_one_side_is_not_shared_across_sides(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa1", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pa2", "a", "ea", "yellow", "color"))
        engine.add_projection(text_projection("pb1", "b", "eb", "duck", "name"))
        engine.add_projection(text_projection("pb2", "b", "eb", "yellow", "color"))
        self.assertEqual(
            engine.explore_pair("a", "b").provenance_status,
            ProvenanceStatus.DISTINCT_DECLARED_ORIGINS,
        )

    # --- v0.4.2 ---

    def test_same_evidence_id_is_shared_even_when_origin_group_is_none(self):
        engine = make_engine()
        engine.add_evidence(EvidenceRef("bare", "doc", "bare.txt", None))
        engine.add_projection(text_projection("pa", "a", "bare", "duck"))
        engine.add_projection(text_projection("pb", "b", "bare", "duck"))
        self.assertEqual(
            engine.explore_pair("a", "b").provenance_status,
            ProvenanceStatus.SHARED_EVIDENCE_RECORD,
        )

    def test_edge_budget_does_not_charge_reverse_inspection(self):
        engine = make_engine(MPPEConfig(max_edges_inspected=3))
        for object_id, evidence in (("a", "ea"), ("b", "eb"), ("c", "ec")):
            engine.add_projection(text_projection(f"p-{object_id}", object_id, evidence, "duck"))
        engine.add_relation(Relation("a", "b", "edge"))
        engine.add_relation(Relation("b", "c", "edge"))
        engine.add_relation(Relation("c", "a", "edge"))
        result = engine.explore_neighborhood("a", depth=2)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.pairs), 3)
        self.assertEqual(result.budget["edges_inspected"], 3)

    def test_incomplete_error_still_exposes_successful_high_feature(self):
        engine = make_engine()
        engine.register_comparator(ProjectionType.CUSTOM, "boom", lambda a, b: float("nan"))
        engine.add_projection(text_projection("pa", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck", "name"))
        engine.add_projection(Projection("ca", "a", "blob", ProjectionType.CUSTOM, "x", "ea", "c-v1"))
        engine.add_projection(Projection("cb", "b", "blob", ProjectionType.CUSTOM, "y", "eb", "c-v1"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_ERROR)
        self.assertEqual(result.signal_label, SignalLabel.INCOMPLETE)
        self.assertEqual(result.descriptive_signal, SignalLabel.LOOKS_LIKE)
        self.assertEqual(result.to_it_looks_like()["descriptive_signal"], "LOOKS_LIKE")
        self.assertFalse(result.to_it_looks_like()["claim_allowed"])

    def test_min_channels_for_pattern_is_configurable(self):
        engine = make_engine(MPPEConfig(min_channels_for_pattern=3))
        engine.add_projection(text_projection("pa1", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pb1", "b", "eb", "duck", "name"))
        engine.add_projection(text_projection("pa2", "a", "ea", "yellow", "color"))
        engine.add_projection(text_projection("pb2", "b", "eb", "yellow", "color"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.signal_label, SignalLabel.LOOKS_LIKE)
        self.assertNotEqual(result.signal_label, SignalLabel.MULTI_PROJECTION_PATTERN_CANDIDATE)

    def test_min_channels_below_two_rejected(self):
        with self.assertRaises(ValueError):
            MPPEConfig(min_channels_for_pattern=1)

    def test_no_edges_incident_to_root_reason(self):
        engine = make_engine()
        result = engine.explore_neighborhood("a", depth=2)
        self.assertEqual(result.reason, "no_edges_incident_to_root")
        self.assertTrue(result.complete)

    def test_signals_by_type_helper(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck"))
        summary = engine.signals_by_type((engine.explore_pair("a", "b"),))
        self.assertEqual(summary.get("LOOKS_LIKE"), 1)

    def test_summary_lists_types_without_comparator(self):
        engine = make_engine()
        missing = engine.summary()["types_without_comparator"]
        self.assertIn("semantic", missing)
        self.assertIn("color", missing)
        self.assertNotIn("keyword", missing)


    # --- v0.4.3 regression coverage ---

    def test_numeric_opposite_sign_overflow_is_scaled_before_subtraction(self):
        engine = make_engine()
        engine.add_projection(Projection(
            "pa", "a", "value", ProjectionType.NUMERIC,
            1e308, "ea", "numeric-v1", unit="u", scale=1e308,
        ))
        engine.add_projection(Projection(
            "pb", "b", "value", ProjectionType.NUMERIC,
            -1e308, "eb", "numeric-v1", unit="u", scale=1e308,
        ))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.COMPLETE)
        self.assertAlmostEqual(result.features[0].score, 1 / 3)

    def test_inexact_large_integer_is_rejected(self):
        with self.assertRaises(ValueError):
            Projection(
                "p", "a", "value", ProjectionType.NUMERIC,
                2**53 + 1, "ea", "numeric-v1", unit="u", scale=1,
            )

    def test_exact_large_integer_is_allowed(self):
        p = Projection(
            "p", "a", "value", ProjectionType.NUMERIC,
            2**53, "ea", "numeric-v1", unit="u", scale=1,
        )
        self.assertEqual(p.value, float(2**53))

    def test_huge_integer_overflow_is_reported_as_value_error(self):
        with self.assertRaises(ValueError):
            Projection(
                "p", "a", "value", ProjectionType.NUMERIC,
                10**1000, "ea", "numeric-v1", unit="u", scale=1,
            )

    def test_one_sided_channel_is_incomplete_data(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck", "name"))
        engine.add_projection(text_projection("pc", "a", "ea", "yellow", "color"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_DATA)
        self.assertEqual(result.descriptive_signal, SignalLabel.LOOKS_LIKE)
        self.assertEqual(result.signal_label, SignalLabel.INCOMPLETE)
        self.assertTrue(any("channel missing on right side" in s for s in result.skipped))

    def test_known_shared_origin_survives_other_unknown_origins(self):
        engine = make_engine()
        engine.add_evidence(EvidenceRef("shared-a", "doc", "a", "shared"))
        engine.add_evidence(EvidenceRef("shared-b", "doc", "b", "shared"))
        engine.add_evidence(EvidenceRef("unknown-a", "doc", "ua", None))
        engine.add_evidence(EvidenceRef("unknown-b", "doc", "ub", None))
        engine.add_projection(text_projection("pa1", "a", "shared-a", "duck", "name"))
        engine.add_projection(text_projection("pb1", "b", "shared-b", "duck", "name"))
        engine.add_projection(text_projection("pa2", "a", "unknown-a", "yellow", "color"))
        engine.add_projection(text_projection("pb2", "b", "unknown-b", "yellow", "color"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.provenance_status, ProvenanceStatus.SHARED_DECLARED_ORIGIN)
        self.assertIn("unknown", result.provenance_note)

    def test_min_channels_rejects_boolean(self):
        with self.assertRaises(ValueError):
            MPPEConfig(min_channels_for_pattern=True)

    def test_missing_comparator_is_reported_as_incomplete_data(self):
        engine = make_engine()
        engine.add_projection(Projection(
            "pa", "a", "semantic", ProjectionType.SEMANTIC,
            "meaning-a", "ea", "semantic-space-v1",
        ))
        engine.add_projection(Projection(
            "pb", "b", "semantic", ProjectionType.SEMANTIC,
            "meaning-b", "eb", "semantic-space-v1",
        ))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_DATA)
        self.assertEqual(result.signal_label, SignalLabel.INCOMPLETE)
        self.assertTrue(any("no comparator" in s for s in result.skipped))

    def test_neighborhood_separates_traversal_from_pair_analysis(self):
        engine = make_engine()
        engine.register_comparator(ProjectionType.CUSTOM, "bad", lambda a, b: float("nan"))
        engine.add_projection(Projection(
            "pa", "a", "custom", ProjectionType.CUSTOM, "x", "ea", "custom-v1",
        ))
        engine.add_projection(Projection(
            "pb", "b", "custom", ProjectionType.CUSTOM, "y", "eb", "custom-v1",
        ))
        engine.add_relation(Relation("a", "b", "edge"))
        result = engine.explore_neighborhood("a", depth=1)
        self.assertTrue(result.traversal_complete)
        self.assertTrue(result.complete)  # legacy alias = traversal only
        self.assertFalse(result.all_pair_analyses_complete)
        payload = result.to_dict()
        self.assertTrue(payload["traversal_complete"])
        self.assertFalse(payload["all_pair_analyses_complete"])

    def test_empty_neighborhood_analysis_status_is_not_applicable(self):
        engine = make_engine()
        result = engine.explore_neighborhood("a", depth=1)
        self.assertTrue(result.traversal_complete)
        self.assertIsNone(result.all_pair_analyses_complete)
        self.assertEqual(result.reason, "no_edges_incident_to_root")

    def test_disjoint_channel_sets_are_reported_as_incomplete_data(self):
        engine = make_engine()
        engine.add_projection(text_projection("pa", "a", "ea", "duck", "name"))
        engine.add_projection(text_projection("pb", "b", "eb", "yellow", "color"))
        result = engine.explore_pair("a", "b")
        self.assertEqual(result.status, PairStatus.INCOMPLETE_DATA)
        self.assertTrue(result.skipped)
        self.assertEqual(result.descriptive_signal, SignalLabel.NO_COMPARABLE_DATA)


    def test_pair_budget_exhaustion_does_not_spend_extra_edge_budget(self):
        engine = make_engine(MPPEConfig(max_pairs=1, max_edges_inspected=10))
        for object_id, evidence in (("a", "ea"), ("b", "eb"), ("c", "ec")):
            engine.add_projection(text_projection(f"p-{object_id}", object_id, evidence, "duck"))
        engine.add_relation(Relation("a", "b", "edge"))
        engine.add_relation(Relation("a", "c", "edge"))
        result = engine.explore_neighborhood("a", depth=1)
        self.assertEqual(result.reason, "pair_budget_exhausted")
        self.assertEqual(result.budget["edges_inspected"], 1)
        self.assertEqual(result.budget["pairs_used"], 1)


    def test_pair_output_declares_schema_and_pattern_threshold(self):
        engine = make_engine(MPPEConfig(min_channels_for_pattern=3))
        engine.add_projection(text_projection("pa", "a", "ea", "duck"))
        engine.add_projection(text_projection("pb", "b", "eb", "duck"))
        payload = engine.explore_pair("a", "b").to_it_looks_like()
        self.assertEqual(payload["schema"], "mppe.pair.v2")
        self.assertEqual(payload["min_channels_for_pattern"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)