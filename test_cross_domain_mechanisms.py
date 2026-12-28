import json
import unittest

from cross_domain_mechanisms import (
    ComparisonStatus, CrossDomainMechanismRecognizer, DomainVariable,
    MathematicalModel, VariableMapping, model_fingerprint,
)


def variable(name, kind="scalar", unit="unitless"):
    return DomainVariable(name, kind, unit)


def model(mid, domain, expression, variables, output_kind="scalar", output_unit="unitless"):
    return MathematicalModel(mid, domain, expression, tuple(variables), output_kind, output_unit)


class ModelValidationTests(unittest.TestCase):
    def test_rejects_unknown_variable(self):
        with self.assertRaisesRegex(ValueError, "unknown variable"):
            model("a", "test", "x + y", [variable("x")])

    def test_rejects_python_attribute_access(self):
        with self.assertRaises(ValueError):
            model("a", "test", "x.__class__", [variable("x")])

    def test_rejects_function_injection(self):
        with self.assertRaises(ValueError):
            model("a", "test", "__import__('os')", [variable("x")])

    def test_rejects_non_numeric_constant(self):
        with self.assertRaises(ValueError):
            model("a", "test", "'hello'", [variable("x")])

    def test_rejects_duplicate_variable_names(self):
        with self.assertRaises(ValueError):
            model("a", "test", "x + 1", [variable("x"), variable("x")])

    def test_rejects_non_finite_constant(self):
        with self.assertRaises(ValueError):
            model("a", "test", "1e999", [variable("x")])

    def test_rejects_reserved_function_as_variable_name(self):
        with self.assertRaises(ValueError):
            variable("sin")


class EquivalenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = CrossDomainMechanismRecognizer(probes=7)

    def test_same_structure_with_renamed_variables(self):
        self.engine.add_model(model("chip", "electronics", "(voltage * current) + resistance",
            [variable("voltage", unit="V"), variable("current", unit="A"), variable("resistance", unit="W")],
            output_unit="W"))
        self.engine.add_model(model("flow", "fluid", "(pressure * flow) + drag",
            [variable("pressure", unit="V"), variable("flow", unit="A"), variable("drag", unit="W")],
            output_unit="W"))
        result = self.engine.compare("chip", "flow", [
            VariableMapping("voltage", "pressure"),
            VariableMapping("current", "flow"),
            VariableMapping("resistance", "drag"),
        ])
        self.assertEqual(result.status, ComparisonStatus.EQUIVALENT)
        self.assertEqual(result.probes_passed, 7)
        self.assertTrue(result.structural_match)

    def test_commutative_addition_is_canonicalized(self):
        self.engine.add_model(model("a", "one", "x + y", [variable("x"), variable("y")]))
        self.engine.add_model(model("b", "two", "b + a", [variable("a"), variable("b")]))
        result = self.engine.compare("a", "b", [VariableMapping("x", "a"), VariableMapping("y", "b")])
        self.assertEqual(result.status, ComparisonStatus.EQUIVALENT)

    def test_commutative_multiplication_is_canonicalized(self):
        self.engine.add_model(model("a", "one", "x * y", [variable("x"), variable("y")]))
        self.engine.add_model(model("b", "two", "b * a", [variable("a"), variable("b")]))
        self.assertEqual(self.engine.compare("a", "b", [VariableMapping("x", "a"), VariableMapping("y", "b")]).status,
                         ComparisonStatus.EQUIVALENT)

    def test_noncommutative_order_is_preserved(self):
        self.engine.add_model(model("a", "one", "x - y", [variable("x"), variable("y")]))
        self.engine.add_model(model("b", "two", "b - a", [variable("a"), variable("b")]))
        result = self.engine.compare("a", "b", [VariableMapping("x", "a"), VariableMapping("y", "b")])
        self.assertEqual(result.status, ComparisonStatus.STRUCTURAL_MISMATCH)

    def test_functions_are_compared(self):
        self.engine.add_model(model("a", "one", "sin(x) + 2", [variable("x")]))
        self.engine.add_model(model("b", "two", "sin(y) + 2", [variable("y")]))
        self.assertEqual(self.engine.compare("a", "b", [VariableMapping("x", "y")]).status,
                         ComparisonStatus.EQUIVALENT)

    def test_unit_mismatch_surfaces_structure_without_claiming_equivalence(self):
        self.engine.add_model(model("a", "one", "x * 2", [variable("x", unit="metre")]))
        self.engine.add_model(model("b", "two", "y * 2", [variable("y", unit="second")]))
        result = self.engine.compare("a", "b", [VariableMapping("x", "y")])
        self.assertEqual(result.status, ComparisonStatus.STRUCTURAL_MATCH_CONTRACT_UNRESOLVED)
        self.assertTrue(result.structural_match)
        self.assertEqual(result.probes_completed, 0)

    def test_value_kind_mismatch_surfaces_structure(self):
        self.engine.add_model(model("a", "one", "x + 1", [variable("x", kind="scalar")]))
        self.engine.add_model(model("b", "two", "y + 1", [variable("y", kind="color_channel")]))
        result = self.engine.compare("a", "b", [VariableMapping("x", "y")])
        self.assertEqual(result.status, ComparisonStatus.STRUCTURAL_MATCH_CONTRACT_UNRESOLVED)
        self.assertTrue(result.structural_match)

    def test_output_unit_mismatch_surfaces_structure(self):
        self.engine.add_model(model("a", "one", "x + 1", [variable("x")], output_unit="joule"))
        self.engine.add_model(model("b", "two", "y + 1", [variable("y")], output_unit="watt"))
        result = self.engine.compare("a", "b", [VariableMapping("x", "y")])
        self.assertEqual(result.status, ComparisonStatus.STRUCTURAL_MATCH_CONTRACT_UNRESOLVED)
        self.assertTrue(result.structural_match)

    def test_missing_mapping_is_incomplete(self):
        self.engine.add_model(model("a", "one", "x + y", [variable("x"), variable("y")]))
        self.engine.add_model(model("b", "two", "a + b", [variable("a"), variable("b")]))
        result = self.engine.compare("a", "b", [VariableMapping("x", "a")])
        self.assertEqual(result.status, ComparisonStatus.INSUFFICIENT_MAPPING)

    def test_mapping_must_be_one_to_one(self):
        self.engine.add_model(model("a", "one", "x + y", [variable("x"), variable("y")]))
        self.engine.add_model(model("b", "two", "a + b", [variable("a"), variable("b")]))
        result = self.engine.compare("a", "b", [VariableMapping("x", "a"), VariableMapping("y", "a")])
        self.assertEqual(result.status, ComparisonStatus.INCOMPATIBLE_CONTRACT)

    def test_mapping_must_cover_both_models(self):
        self.engine.add_model(model("a", "one", "x", [variable("x")]))
        self.engine.add_model(model("b", "two", "a + b", [variable("a"), variable("b")]))
        result = self.engine.compare("a", "b", [VariableMapping("x", "a")])
        self.assertEqual(result.status, ComparisonStatus.INSUFFICIENT_MAPPING)

    def test_same_structure_is_not_a_causal_claim(self):
        self.engine.add_model(model("market", "finance", "x * y", [variable("x"), variable("y")]))
        self.engine.add_model(model("network", "social_network", "a * b", [variable("a"), variable("b")]))
        result = self.engine.compare("market", "network", [VariableMapping("x", "a"), VariableMapping("y", "b")])
        self.assertTrue(any("does not establish a shared causal mechanism" in item for item in result.limitations))
        self.assertEqual(result.status, ComparisonStatus.EQUIVALENT)

    def test_mapping_discovery_preserves_commutative_ambiguity(self):
        self.engine.add_model(model("a", "one", "x * y", [variable("x"), variable("y")]))
        self.engine.add_model(model("b", "two", "a * b", [variable("a"), variable("b")]))
        found = self.engine.discover_mappings("a", "b")
        self.assertTrue(found.search_complete)
        self.assertEqual(len(found.candidates), 2)
        self.assertNotEqual(found.candidates[0].mapping, found.candidates[1].mapping)

    def test_mapping_discovery_reports_search_budget(self):
        self.engine.add_model(model("a", "one", "x + y", [variable("x"), variable("y")]))
        self.engine.add_model(model("b", "two", "a + b", [variable("a"), variable("b")]))
        found = self.engine.discover_mappings("a", "b", max_search=1)
        self.assertFalse(found.search_complete)
        self.assertEqual(found.mappings_examined, 1)

    def test_source_refs_and_assumptions_survive_into_result(self):
        self.engine.add_model(MathematicalModel("a", "one", "x + 1", (variable("x"),),
            "scalar", "unitless", ("paper:a",), ("x is positive",)))
        self.engine.add_model(MathematicalModel("b", "two", "y + 1", (variable("y"),),
            "scalar", "unitless", ("paper:b",), ("y is positive",)))
        payload = self.engine.compare("a", "b", [VariableMapping("x", "y")]).to_dict()
        self.assertEqual(payload["left_source_refs"], ["paper:a"])
        self.assertEqual(payload["right_source_refs"], ["paper:b"])
        self.assertEqual(payload["left_assumptions"], ["x is positive"])
        self.assertEqual(payload["right_assumptions"], ["y is positive"])


class ProbeAndBudgetTests(unittest.TestCase):
    def test_deterministic_json(self):
        e = CrossDomainMechanismRecognizer(probes=4)
        e.add_model(model("a", "one", "x ** 2 + 1", [variable("x")]))
        e.add_model(model("b", "two", "y ** 2 + 1", [variable("y")]))
        r = e.compare("a", "b", [VariableMapping("x", "y")])
        self.assertEqual(r.to_json(), r.to_json())
        json.loads(r.to_json())

    def test_division_by_zero_probe_is_recorded_not_crash(self):
        e = CrossDomainMechanismRecognizer(probes=2)
        e.add_model(model("a", "one", "1 / (x - 0.696)", [variable("x")]))
        e.add_model(model("b", "two", "1 / (y - 0.696)", [variable("y")]))
        r = e.compare("a", "b", [VariableMapping("x", "y")])
        self.assertEqual(r.status, ComparisonStatus.PROBE_MISMATCH)
        self.assertEqual(r.probes_completed, 2)
        self.assertTrue(any(not p.passed for p in r.probes))

    def test_exponent_is_bounded_at_evaluation(self):
        e = CrossDomainMechanismRecognizer(probes=1)
        e.add_model(model("a", "one", "x ** 20", [variable("x")]))
        e.add_model(model("b", "two", "y ** 20", [variable("y")]))
        self.assertEqual(e.compare("a", "b", [VariableMapping("x", "y")]).status,
                         ComparisonStatus.PROBE_MISMATCH)

    def test_model_budget(self):
        e = CrossDomainMechanismRecognizer(max_models=1)
        e.add_model(model("a", "one", "x", [variable("x")]))
        with self.assertRaises(ValueError):
            e.add_model(model("b", "two", "y", [variable("y")]))

    def test_pair_budget_is_reported(self):
        e = CrossDomainMechanismRecognizer(max_pairs=1)
        for mid in ("a", "b", "c"):
            e.add_model(model(mid, mid, "x + 1", [variable("x")]))
        results = e.compare_all({("a", "b"): [VariableMapping("x", "x")]})
        self.assertEqual(len(results), 2)
        self.assertEqual(results[-1].status, ComparisonStatus.INCOMPLETE_BUDGET)

    def test_compare_all_reports_missing_mapping(self):
        e = CrossDomainMechanismRecognizer()
        e.add_model(model("a", "one", "x", [variable("x")]))
        e.add_model(model("b", "two", "y", [variable("y")]))
        self.assertEqual(e.compare_all({})[0].status, ComparisonStatus.INSUFFICIENT_MAPPING)

    def test_fingerprint_is_stable_and_sensitive_to_contract(self):
        a = model("a", "one", "x + 1", [variable("x")])
        b = model("b", "two", "x + 1", [variable("x", unit="metre")])
        self.assertEqual(model_fingerprint(a), model_fingerprint(a))
        self.assertNotEqual(model_fingerprint(a), model_fingerprint(b))

    def test_rejects_bool_probe_count(self):
        with self.assertRaises(ValueError):
            CrossDomainMechanismRecognizer(probes=True)

    def test_rejects_negative_tolerance(self):
        with self.assertRaises(ValueError):
            CrossDomainMechanismRecognizer(relative_tolerance=-1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
