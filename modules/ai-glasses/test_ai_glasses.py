import contextlib
import dataclasses
import io
import json
import unittest

import ai_glasses
from ai_glasses import (
    AIGlasses,
    AIEngagement,
    DivergenceKind,
    EpistemicStatus,
    EvidenceRef,
    HumanContext,
    Pathway,
    Projection,
    Scale,
    Space,
    Transformation,
    compose_status,
)


def engine(**kwargs) -> AIGlasses:
    g = AIGlasses(rule_setter="rule_team", decision_authority="org", **kwargs)
    g.add_evidence(EvidenceRef("e1", "doc", "a.txt", "origin_a"))
    g.add_evidence(EvidenceRef("e2", "doc", "b.txt", "origin_b"))
    g.add_evidence(EvidenceRef("e3", "doc", "c.txt", "origin_c"))
    return g


def proj(pid, subject="s", claim="c", space=Space.EXECUTION, scale=Scale.MICRO,
         value="x", status=EpistemicStatus.OBSERVED, ev="e1", **kwargs) -> Projection:
    return Projection(pid, subject, claim, space, scale, value, status, ev, **kwargs)


class ProjectionValidationTests(unittest.TestCase):

    def test_projection_requires_registered_evidence(self):
        g = engine()
        with self.assertRaises(ValueError):
            g.add_projection(proj("p1", ev="missing"))

    def test_projection_is_hashable(self):
        # Regression for L1 / N11: hash() must not raise.
        self.assertEqual(len({proj("p1")}), 1)

    def test_containers_and_bytes_are_refused(self):
        # Regression for N11: no raw media or containers in projections.
        for bad in ([1], {"a": 1}, b"raw-bytes"):
            with self.subTest(value=type(bad).__name__):
                with self.assertRaises(TypeError):
                    proj("p1", value=bad)

    def test_declaration_cannot_be_observed(self):
        # G5 / regression for N2 at the declaration level.
        with self.assertRaises(ValueError):
            proj("p1", space=Space.DECLARATION, status=EpistemicStatus.OBSERVED)

    def test_nan_is_refused(self):
        with self.assertRaises(ValueError):
            proj("p1", value=float("nan"))

    def test_timestamps_are_normalized_to_utc(self):
        with self.assertRaises(ValueError):
            proj("p1", observed_at="2026-01-01T10:00:00")
        local = proj("p2", observed_at="2026-01-01T10:00:00+01:00")
        self.assertEqual(local.observed_at, "2026-01-01T09:00:00+00:00")
        utc_z = proj("p3", observed_at="2026-01-01T09:00:00Z")
        self.assertEqual(utc_z.observed_at, "2026-01-01T09:00:00+00:00")

    def test_duplicate_projection_id_is_rejected(self):
        g = engine()
        g.add_projection(proj("p1"))
        with self.assertRaises(ValueError):
            g.add_projection(proj("p1"))

    def test_projection_limit(self):
        g = engine(max_projections=1)
        g.add_projection(proj("p1"))
        with self.assertRaises(ValueError):
            g.add_projection(proj("p2"))

    def test_rule_setter_must_be_named(self):
        # Responsibility must be visible by construction, not optional.
        with self.assertRaises(ValueError):
            AIGlasses(rule_setter="  ", decision_authority="org")


class OverlayAndDivergenceTests(unittest.TestCase):

    def test_overlay_keeps_uncited_projections(self):
        # Regression for N6.
        g = engine()
        for pid in ("p1", "p2", "p3"):
            g.add_projection(proj(pid, claim="c", value="x"))
        self.assertEqual(g.overlay("s")["projection_ids"], ["p1", "p2", "p3"])

    def test_unknown_subject_is_error_not_empty_result(self):
        g = engine()
        with self.assertRaises(ValueError):
            g.overlay("nobody")

    def test_same_value_across_scales_is_not_a_divergence(self):
        # Regression for N4: multi-scale coverage is not a conflict.
        g = engine()
        g.add_projection(proj("p1", value="yes", scale=Scale.MICRO))
        g.add_projection(proj("p2", value="yes", scale=Scale.HUMANITY, space=Space.SEMANTIC))
        self.assertEqual(g.divergences("s"), ())

    def test_different_claims_at_different_scales_are_not_a_divergence(self):
        g = engine()
        g.add_projection(proj("p1", claim="a", value="x", scale=Scale.BIG, space=Space.SEMANTIC))
        g.add_projection(proj("p2", claim="b", value="y", scale=Scale.MICRO, space=Space.SEMANTIC))
        self.assertEqual(g.divergences("s"), ())

    def test_disagreement_across_scales_is_preserved_even_when_one_side_is_not_cited(self):
        # Regression for N1 / N6.
        g = engine()
        g.add_projection(proj("p1", value="yes", scale=Scale.MICRO, status=EpistemicStatus.OBSERVED))
        g.add_projection(proj("p2", value="no", scale=Scale.HUMANITY, space=Space.SEMANTIC,
                              status=EpistemicStatus.RECONSTRUCTED, ev="e2"))
        self.assertEqual(
            [d.kind for d in g.divergences("s")],
            [DivergenceKind.DISAGREEMENT],
        )
        interp = g.interpret("s", "stmt", ["p1"])
        self.assertEqual(
            [d.kind for d in interp.divergences],
            [DivergenceKind.DISAGREEMENT],
        )
        self.assertEqual(interp.uncited, ("p2",))

    def test_declaration_matching_execution_is_not_flagged(self):
        # Regression for N3: presence alone is not a gap.
        g = engine()
        g.add_projection(proj("p1", space=Space.DECLARATION, scale=Scale.BIG,
                              value="protected", status=EpistemicStatus.DOCUMENTED))
        g.add_projection(proj("p2", value="protected"))
        self.assertEqual(g.divergences("s"), ())

    def test_declaration_execution_divergence_is_detected(self):
        g = engine()
        g.add_projection(proj("p1", space=Space.DECLARATION, scale=Scale.BIG,
                              value="protected", status=EpistemicStatus.DOCUMENTED))
        g.add_projection(proj("p2", value="filter passed"))
        divs = g.divergences("s")
        self.assertEqual(len(divs), 1)
        self.assertIs(divs[0].kind, DivergenceKind.DECLARATION_EXECUTION_DIVERGENCE)

    def test_declaration_without_execution_is_unverified(self):
        g = engine()
        g.add_projection(proj("p1", space=Space.DECLARATION, scale=Scale.BIG,
                              value="protected", status=EpistemicStatus.DOCUMENTED))
        divs = g.divergences("s")
        self.assertEqual([d.kind for d in divs], [DivergenceKind.UNVERIFIED_DECLARATION])


class InterpretationTests(unittest.TestCase):

    def test_claim_status_is_always_hypothesis_even_when_evidence_is_observed(self):
        # Regression for N2 / G3.
        g = engine()
        g.add_projection(proj("p1", value="x", status=EpistemicStatus.OBSERVED, ev="e1"))
        g.add_projection(proj("p2", space=Space.RELATIONAL, value="x",
                              status=EpistemicStatus.OBSERVED, ev="e2"))
        interp = g.interpret("s", "stmt", ["p1", "p2"])
        self.assertIs(interp.claim_status, EpistemicStatus.HYPOTHESIS)
        self.assertIs(interp.evidence_status, EpistemicStatus.OBSERVED)

    def test_observed_interpretation_cannot_be_constructed(self):
        g = engine()
        g.add_projection(proj("p1"))
        interp = g.interpret("s", "stmt", ["p1"])
        with self.assertRaises(ValueError):
            dataclasses.replace(interp, claim_status=EpistemicStatus.OBSERVED)

    def test_divergence_caps_evidence_status(self):
        g = engine()
        g.add_projection(proj("p1", value="yes", scale=Scale.MICRO, status=EpistemicStatus.OBSERVED))
        g.add_projection(proj("p2", value="no", scale=Scale.HUMANITY, space=Space.SEMANTIC,
                              status=EpistemicStatus.OBSERVED, ev="e2"))
        interp = g.interpret("s", "stmt", ["p1", "p2"])
        self.assertIs(interp.evidence_status, EpistemicStatus.RECONSTRUCTED)

    def test_unknown_citation_is_rejected(self):
        g = engine()
        g.add_projection(proj("p1"))
        with self.assertRaises(ValueError):
            g.interpret("s", "stmt", ["nope"])

    def test_empty_citation_is_rejected(self):
        g = engine()
        g.add_projection(proj("p1"))
        with self.assertRaises(ValueError):
            g.interpret("s", "stmt", [])

    def test_string_citation_is_rejected(self):
        g = engine()
        g.add_projection(proj("p1"))
        with self.assertRaises(TypeError):
            g.interpret("s", "stmt", "p1")

    def test_cross_subject_citation_is_rejected(self):
        g = engine()
        g.add_projection(proj("p1", subject="s"))
        g.add_projection(proj("p9", subject="t"))
        with self.assertRaises(ValueError):
            g.interpret("s", "stmt", ["p1", "p9"])

    def test_declaration_only_is_limited_and_capped(self):
        # Regression for G5: declaration is not execution.
        g = engine()
        g.add_projection(proj("p1", space=Space.DECLARATION, scale=Scale.BIG,
                              value="protected", status=EpistemicStatus.DOCUMENTED))
        interp = g.interpret("s", "stmt", ["p1"])
        self.assertTrue(any("does not establish" in x for x in interp.limitations))
        self.assertIs(interp.evidence_status, EpistemicStatus.RECONSTRUCTED)

    def test_lineage_caps_status_and_is_disclosed(self):
        # Regression for N13 / C7.
        g = engine()
        g.add_transformation(Transformation("t1", "clip_orig", "clip_v2", "edit",
                                            steps_documented=False, evidence_id="e3"))
        g.add_projection(proj("p1", value="x", status=EpistemicStatus.OBSERVED,
                              material_ref="clip_v2"))
        interp = g.interpret("s", "stmt", ["p1"])
        self.assertEqual(interp.lineage, ("t1",))
        self.assertIs(interp.evidence_status, EpistemicStatus.RECONSTRUCTED)
        self.assertTrue(any("transformation step" in x for x in interp.limitations))
        self.assertTrue(any("undocumented" in x for x in interp.limitations))

    def test_transformation_cycle_is_rejected(self):
        g = engine()
        g.add_transformation(Transformation("t1", "A", "B", "k", True, "e1"))
        g.add_transformation(Transformation("t2", "B", "C", "k", True, "e1"))
        with self.assertRaises(ValueError):
            g.add_transformation(Transformation("t3", "C", "A", "k", True, "e1"))

    def test_transformation_self_loop_is_rejected(self):
        with self.assertRaises(ValueError):
            Transformation("t", "a", "a", "k", True, "e1")

    def test_human_context_is_referenced_not_exported(self):
        # Regression for N8 / G4.
        g = engine()
        g.add_human_context(HumanContext("u1", "SECRET_SITUATION_TEXT", ("child_audience",)))
        g.add_projection(proj("p1", scale=Scale.HUMANITY, space=Space.SEMANTIC))
        interp = g.interpret("s", "stmt", ["p1"], human_ref="u1")
        dumped = json.dumps(interp.as_signal(), ensure_ascii=False)
        self.assertNotIn("SECRET_SITUATION_TEXT", dumped)
        self.assertEqual(interp.human_ref, "u1")

    def test_human_context_does_not_force_a_humanity_scale_projection(self):
        # AI Glasses are AI-facing; no mandatory human-view checklist is imposed.
        g = engine()
        g.add_human_context(HumanContext("u1", "situation"))
        g.add_projection(proj("p1", space=Space.SEMANTIC, scale=Scale.BIG, value="x"))
        with_context = g.interpret("s", "stmt", ["p1"], human_ref="u1")
        self.assertEqual(with_context.divergences, ())
        self.assertFalse(any("humanity-scale" in x for x in with_context.limitations))

    def test_ai_engagement_is_separate_from_it_looks_like_observation(self):
        g = engine()
        g.add_projection(proj("p1", value="activity pattern observed"))
        interp = g.interpret(
            "s", "It looks like a repeated activity pattern", ["p1"],
            ai_engagement=AIEngagement.PAUSE,
            engagement_note="The next step depends on unresolved context.",
        )
        signal = interp.as_signal()
        self.assertEqual(signal["type"], "it_looks_like")
        self.assertEqual(signal["claim_status"], "hypothesis")
        self.assertEqual(signal["ai_engagement"], "pause")
        self.assertIn("unresolved context", signal["engagement_note"])

    def test_ai_can_decline_without_a_person_judgment(self):
        g = engine()
        g.add_projection(proj("p1"))
        interp = g.interpret("s", "It looks like the requested operation is outside scope", ["p1"],
                             ai_engagement=AIEngagement.DECLINE)
        self.assertEqual(interp.ai_engagement, AIEngagement.DECLINE)
        self.assertEqual(interp.claim_status, EpistemicStatus.HYPOTHESIS)

    def test_ai_engagement_defaults_to_unresolved(self):
        g = engine()
        g.add_projection(proj("p1"))
        interp = g.interpret("s", "It looks like x", ["p1"])
        self.assertEqual(interp.ai_engagement, AIEngagement.UNRESOLVED)

    def test_unknown_human_ref_is_rejected(self):
        g = engine()
        g.add_projection(proj("p1"))
        with self.assertRaises(ValueError):
            g.interpret("s", "stmt", ["p1"], human_ref="ghost")

    def test_self_observation_is_computed_from_citations(self):
        # Regression for N9 / G6.
        g = engine()
        g.add_projection(proj("p1", subject="s"))
        g.add_projection(proj("p2", subject="s", claim="d"))
        g.add_projection(proj("p3", subject="t"))
        so = g.interpret("s", "stmt", ["p1"]).self_observation
        self.assertEqual(so.cited, ("p1",))
        self.assertEqual(so.uncited, ("p2",))
        self.assertEqual(so.excluded_other_subjects, 1)
        self.assertEqual(so.rule_setter, "rule_team")
        self.assertEqual(so.decision_authority, "org")

    def test_declaration_rule_is_listed_only_when_declarations_were_cited(self):
        g = engine()
        g.add_projection(proj("p1", space=Space.DECLARATION, scale=Scale.BIG,
                              value="v", status=EpistemicStatus.DOCUMENTED))
        g.add_projection(proj("p2", value="v"))
        with_decl = g.interpret("s", "a", ["p1"])
        without_decl = g.interpret("s", "b", ["p2"])
        self.assertIn(ai_glasses.RULE_DECLARATION, with_decl.self_observation.rules_applied)
        self.assertNotIn(ai_glasses.RULE_DECLARATION, without_decl.self_observation.rules_applied)

    def test_interpretation_is_idempotent(self):
        # Regression for N7: no duplicate interpretations.
        g = engine()
        g.add_projection(proj("p1"))
        first = g.interpret("s", "stmt", ["p1"])
        second = g.interpret("s", "stmt", ["p1"])
        self.assertIs(first, second)
        self.assertEqual(g.summary()["interpretations"], 1)

    def test_new_projection_invalidates_cached_interpretation_state(self):
        # Regression: a later projection must not be hidden by an old cache entry.
        g = engine()
        g.add_projection(proj("p1", value="yes"))
        first = g.interpret("s", "stmt", ["p1"])
        g.add_projection(proj("p2", value="no", scale=Scale.HUMANITY,
                              space=Space.SEMANTIC, ev="e2"))
        second = g.interpret("s", "stmt", ["p1"])
        self.assertIsNot(first, second)
        self.assertEqual(second.uncited, ("p2",))
        self.assertEqual(len(second.divergences), 1)

    def test_new_transformation_invalidates_cached_interpretation_state(self):
        g = engine()
        g.add_projection(proj("p1", material_ref="clip_v2"))
        first = g.interpret("s", "stmt", ["p1"])
        g.add_transformation(Transformation(
            "t1", "clip_original", "clip_v2", "edit", False, "e3"
        ))
        second = g.interpret("s", "stmt", ["p1"])
        self.assertIsNot(first, second)
        self.assertEqual(second.lineage, ("t1",))
        self.assertIs(second.evidence_status, EpistemicStatus.RECONSTRUCTED)

    def test_summary_does_not_double_count_same_divergence_across_interpretations(self):
        g = engine()
        g.add_projection(proj("p1", value="yes"))
        g.add_projection(proj("p2", value="no", scale=Scale.HUMANITY,
                              space=Space.SEMANTIC, ev="e2"))
        g.interpret("s", "statement one", ["p1"])
        g.interpret("s", "statement two", ["p1"])
        self.assertEqual(g.summary()["divergences_by_kind"], {"disagreement": 1})

    def test_statement_is_not_semantically_validated(self):
        # Explicit limitation: registered citations do not prove statement support.
        g = engine()
        g.add_projection(proj("p1", value="a narrow observation"))
        interp = g.interpret("s", "completely unrelated claim", ["p1"])
        self.assertEqual(interp.statement, "completely unrelated claim")

    def test_identical_inputs_give_identical_signals(self):
        # G7.
        def build():
            g = engine()
            g.add_projection(proj("p1", space=Space.DECLARATION, scale=Scale.BIG,
                                  value="v", status=EpistemicStatus.DOCUMENTED))
            g.add_projection(proj("p2", value="w"))
            return g.interpret("s", "stmt", ["p1", "p2"], responsibility_note="note")
        self.assertEqual(build().as_signal(), build().as_signal())

    def test_unknown_subject_in_interpret_is_error(self):
        g = engine()
        g.add_projection(proj("p1"))
        with self.assertRaises(ValueError):
            g.interpret("ghost", "stmt", ["p1"])


class PathwayTests(unittest.TestCase):

    def test_objective_preservation_is_not_defaulted_to_true(self):
        # Regression for N10.
        p = Pathway("a", "desc", "benefit", "cost", "risk")
        self.assertIsNone(p.claims_objective_preserved)

    def test_objective_preservation_must_be_bool_or_none(self):
        with self.assertRaises(TypeError):
            Pathway("a", "desc", "benefit", "cost", "risk", claims_objective_preserved="yes")

    def test_pathway_appears_in_signal_without_claim(self):
        g = engine()
        g.add_projection(proj("p1"))
        interp = g.interpret("s", "stmt", ["p1"], alternatives=[
            Pathway("a", "desc", "benefit", "cost", "risk"),
        ])
        self.assertIsNone(interp.as_signal()["alternatives"][0]["claims_objective_preserved"])


class HelperTests(unittest.TestCase):

    def test_compose_status_empty_is_unresolved(self):
        self.assertIs(compose_status([]), EpistemicStatus.UNRESOLVED)

    def test_compose_status_weakest_link(self):
        self.assertIs(
            compose_status([EpistemicStatus.OBSERVED, EpistemicStatus.UNRESOLVED]),
            EpistemicStatus.UNRESOLVED,
        )

    def test_compose_status_cap(self):
        self.assertIs(
            compose_status([EpistemicStatus.OBSERVED], cap=EpistemicStatus.INFERRED),
            EpistemicStatus.INFERRED,
        )

    def test_demo_runs(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            ai_glasses.demo()
        self.assertIn("it_looks_like", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
