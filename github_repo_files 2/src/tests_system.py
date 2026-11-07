"""various  focused checks for facts, production-rule matching and combined observations."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

from facts import new_facts, FACT_NAMES
from questions import apply_answer, QUESTIONS
from rules import RULES, DIAGNOSES
from engine import run_inference, rule_matches, remaining_relevant_facts, question_is_relevant
from explain import explain_results
from cases.cases import CASES as EVALUATION_CASES
from cases.held_out_cases import CASES as HELD_OUT_CASES, EXCLUDED_CASES, REFINEMENT_CASES, COVERAGE_CASES


class ExpertSystemTests(unittest.TestCase):
    def test_facts_start_unknown(self):
        facts = new_facts()
        self.assertEqual(len(facts), len(FACT_NAMES))
        self.assertTrue(all(value is None for value in facts.values()))

    def test_question_updates_facts(self):
        facts = new_facts()
        apply_answer(facts, "S01", "no")
        self.assertFalse(facts["router_power"])

    def test_router_rules(self):
        examples = [
            {"router_power": False},
            {"router_power": True, "internet_light": "abnormal", "broadband_light": "normal", "modem_ont_light": "normal"},
            {"cables_secure": False},
            {"restart_fixed": True},
        ]
        for example in examples:
            facts = new_facts()
            facts.update(example)
            self.assertIn("router_fault", run_inference(facts))

    def test_line_rules(self):
        examples = [
            {"broadband_light": "abnormal"},
            {"ont_los_light": "red_or_off"},
            {"dial_tone_ok": False},
            {"microfilter_fitted": False},
            {"dsl_sync_drops": True, "restart_fixed": False},
        ]
        for example in examples:
            facts = new_facts()
            facts.update(example)
            self.assertIn("line_fault", run_inference(facts))

    def test_provider_rules(self):
        examples = [
            {"outage_page": True},
            {"device_scope": "all_devices", "wired_works": False, "outage_page": False},
            {"outage_reports_present": True},
        ]
        for example in examples:
            facts = new_facts()
            facts.update(example)
            self.assertIn("isp_outage", run_inference(facts))

    def test_account_rule(self):
        facts = new_facts()
        facts["account_overdue"] = True
        self.assertIn("account_issue", run_inference(facts))

    def test_device_rules(self):
        examples = [
            {"device_scope": "one_device", "device_fails_elsewhere": True},
        ]
        for example in examples:
            facts = new_facts()
            facts.update(example)
            self.assertIn("device_fault", run_inference(facts))

    def test_wifi_rules(self):
        examples = [
            {"wired_works": True, "wifi_works": False, "device_far": True},
            {"wired_works": True, "wifi_works": False, "device_scope": "all_devices"},
        ]
        for example in examples:
            facts = new_facts()
            facts.update(example)
            self.assertIn("wifi_problem", run_inference(facts))

    def test_congestion_rules(self):
        examples = [
            {"slowdown_during_heavy_use": True},
            {"peak_time_slowdown": True, "slowdown_during_heavy_use": True},
        ]
        for example in examples:
            facts = new_facts()
            facts.update(example)
            self.assertIn("congestion", run_inference(facts))

    def test_password_rules(self):
        examples = [
            {"wifi_password": "fails_every_time"},
            {"wifi_password": "wont_autorejoin"},
        ]
        for example in examples:
            facts = new_facts()
            facts.update(example)
            self.assertIn("wrong_password", run_inference(facts))

    def test_unknown_facts_do_not_trigger_rules(self):
        facts = new_facts()
        self.assertEqual(run_inference(facts), {})

    def test_several_matching_rules_are_grouped_under_one_diagnosis(self):
        facts = new_facts()
        facts["device_scope"] = "one_device"
        facts["device_fails_elsewhere"] = True
        result = run_inference(facts)
        self.assertEqual(len(result["device_fault"]["rules"]), 1)
        self.assertEqual([rule["id"] for rule in result["device_fault"]["derivations"]], ["R13"])

    def test_unanswered_question_is_not_recorded_as_no(self):
        facts = new_facts()
        apply_answer(facts, "S11", "haven't checked")
        self.assertIsNone(facts["outage_page"])
        self.assertNotIn("isp_outage", run_inference(facts))

    def test_rule_base_has_twenty_four_rules_and_eight_diagnoses(self):
        self.assertEqual(len(RULES), 24)
        self.assertEqual(len(DIAGNOSES), 8)
        self.assertEqual(sum(1 for rule in RULES if "diagnosis" in rule), 22)
        self.assertEqual(sum(1 for rule in RULES if "derive" in rule), 2)
        self.assertTrue(all("any_conditions" not in rule for rule in RULES))
        for rule in RULES:
            if "diagnosis" in rule:
                self.assertIn(rule["diagnosis"], DIAGNOSES)
            self.assertTrue(rule["explanation"])
            self.assertTrue(rule["sources"])

    def test_diagnoses_are_ordered_by_rule_matches_and_ties_are_kept(self):
        facts = new_facts()
        facts["device_scope"] = "one_device"
        facts["device_fails_elsewhere"] = True
        facts["account_overdue"] = True
        facts["wired_works"] = True
        facts["wifi_works"] = False
        facts["device_far"] = True

        results = run_inference(facts)

        self.assertEqual(list(results.keys()), ["account_issue", "device_fault", "wifi_problem"])
        self.assertEqual(len(results["account_issue"]["rules"]), 1)
        self.assertEqual(len(results["wifi_problem"]["rules"]), 1)
        explanation = explain_results(results)
        self.assertIn("Most-supported", explanation)
        self.assertEqual(explanation.count("Most-supported"), 3)

    def test_no_matching_rule_has_a_clear_no_diagnosis_message(self):
        facts = new_facts()
        facts["internet_light"] = "normal"

        results = run_inference(facts)

        self.assertEqual(results, {})
        self.assertIn("There is not enough information for a diagnosis", explain_results(results))

    def test_inconsistent_router_answers_show_both_matching_rules(self):
        facts = new_facts()
        facts["router_power"] = False
        facts["restart_fixed"] = True

        results = run_inference(facts)

        self.assertIn("router_fault", results)
        self.assertEqual(len(results["router_fault"]["rules"]), 2)
        explanation = explain_results(results)
        self.assertIn("R01", explanation)
        self.assertIn("R04", explanation)

    def test_questions_have_valid_update_options(self):
        self.assertEqual(len(QUESTIONS), 21)
        for question in QUESTIONS:
            self.assertEqual(question["options"], list(question["updates"].keys()))


    def test_combined_fibre_observations_support_line_fault(self):
        facts = new_facts()
        apply_answer(facts, "S01", "yes")
        apply_answer(facts, "S04", "yes, abnormal")
        apply_answer(facts, "S10", "red or off")
        apply_answer(facts, "S20", "yes")
        results = run_inference(facts)
        self.assertEqual(list(results.keys()), ["line_fault"])
        self.assertEqual(results["line_fault"]["rules"][0]["id"], "R06")

    def test_combined_wireless_observations_support_wifi_problem(self):
        facts = new_facts()
        apply_answer(facts, "S01", "yes")
        apply_answer(facts, "S02", "no, it did not fix it")
        apply_answer(facts, "S05", "all devices")
        apply_answer(facts, "S06", "wired works, wifi doesn't")
        results = run_inference(facts)
        self.assertEqual(list(results.keys()), ["wifi_problem"])
        self.assertEqual(results["wifi_problem"]["rules"][0]["id"], "R16")
        self.assertEqual(results["wifi_problem"]["derivations"][0]["id"], "R25")

    def test_competing_device_and_wifi_evidence_returns_both_diagnoses(self):
        facts = new_facts()
        facts["device_scope"] = "one_device"
        facts["device_fails_elsewhere"] = True
        facts["wired_works"] = True
        facts["wifi_works"] = False
        facts["device_far"] = True
        results = run_inference(facts)
        self.assertEqual(list(results.keys()), ["device_fault", "wifi_problem"])
        self.assertEqual(len(results["device_fault"]["rules"]), 1)
        self.assertEqual([rule["id"] for rule in results["device_fault"]["derivations"]], ["R13"])
        self.assertEqual(len(results["wifi_problem"]["rules"]), 1)

    def test_forward_chaining_uses_the_derived_wireless_fact(self):
        facts = new_facts()
        facts["wired_works"] = True
        facts["wifi_works"] = False
        facts["device_scope"] = "all_devices"
        facts["nearby_interference"] = True

        results = run_inference(facts)

        self.assertEqual(list(results.keys()), ["wifi_problem"])
        self.assertEqual(
            [rule["id"] for rule in results["wifi_problem"]["rules"]],
            ["R16", "R23"],
        )
        self.assertEqual(
            [rule["id"] for rule in results["wifi_problem"]["derivations"]],
            ["R25"],
        )
        self.assertNotIn("R25", [rule["id"] for rule in results["wifi_problem"]["rules"]])

    def test_forward_chaining_does_not_derive_without_a_working_wired_connection(self):
        facts = new_facts()
        facts["wired_works"] = False
        facts["wifi_works"] = False
        facts["nearby_interference"] = True

        results = run_inference(facts)

        self.assertNotIn("wifi_problem", results)

    def test_forward_chaining_fires_the_intermediate_rule_once(self):
        facts = new_facts()
        facts["wired_works"] = True
        facts["wifi_works"] = False
        facts["device_scope"] = "all_devices"
        facts["nearby_interference"] = True

        first_result = run_inference(facts)
        second_result = run_inference(facts)

        derivations = first_result["wifi_problem"]["derivations"]
        self.assertEqual(len(derivations), 1)
        self.assertEqual(derivations[0]["id"], "R25")
        self.assertEqual(first_result, second_result)


    def test_r13_derives_single_device_scope_but_does_not_diagnose_alone(self):
        facts = new_facts()
        apply_answer(facts, "S05", "one device only")
        results = run_inference(facts)
        self.assertNotIn("device_fault", results)
        self.assertEqual(results, {})

    def test_r14_requires_single_device_and_failure_on_other_networks(self):
        facts = new_facts()
        apply_answer(facts, "S05", "one device only")
        apply_answer(facts, "S19", "fails everywhere")
        results = run_inference(facts)
        self.assertIn("device_fault", results)
        self.assertEqual([rule["id"] for rule in results["device_fault"]["derivations"]], ["R13"])
        self.assertEqual([rule["id"] for rule in results["device_fault"]["rules"]], ["R14"])

    def test_r17_requires_heavy_use_to_coincide_with_slowdown(self):
        facts = new_facts()
        apply_answer(facts, "S16", "yes, during the slowdown")
        self.assertIn("congestion", run_inference(facts))

        facts = new_facts()
        apply_answer(facts, "S16", "no, not at the same time")
        self.assertNotIn("congestion", run_inference(facts))

    def test_r18_requires_both_peak_time_slowdown_and_heavy_use(self):
        r18 = next(rule for rule in RULES if rule["id"] == "R18")
        self.assertTrue(rule_matches(r18, {
            "peak_time_slowdown": True,
            "slowdown_during_heavy_use": True,
        }))
        self.assertFalse(rule_matches(r18, {
            "peak_time_slowdown": True,
            "slowdown_during_heavy_use": False,
        }))
        self.assertFalse(rule_matches(r18, {
            "peak_time_slowdown": False,
            "slowdown_during_heavy_use": True,
        }))
        self.assertFalse(rule_matches(r18, {
            "peak_time_slowdown": True,
            "slowdown_during_heavy_use": None,
        }))
        self.assertEqual(r18["sources"], ["F002", "F004", "F087"])

    def test_r20_explains_autojoin_without_claiming_password_is_wrong(self):
        facts = new_facts()
        apply_answer(facts, "S15", "used to work, won't auto-rejoin")
        results = run_inference(facts)
        self.assertIn("wrong_password", results)
        explanation = results["wrong_password"]["rules"][0]["explanation"].lower()
        self.assertIn("auto-join", explanation)
        self.assertIn("does not show", explanation)
        self.assertIn("saved-network settings", DIAGNOSES["wrong_password"]["name"].lower())
        self.assertNotIn("incorrect or outdated wi-fi password", DIAGNOSES["wrong_password"]["description"].lower())

    def test_r21_requires_repeated_sync_loss_and_no_router_resolution(self):
        facts = new_facts()
        apply_answer(facts, "S25", "yes, repeated DSL/WAN drops")
        apply_answer(facts, "S02", "no, it did not fix it")
        self.assertIn("line_fault", run_inference(facts))

        facts = new_facts()
        apply_answer(facts, "S25", "yes, repeated DSL/WAN drops")
        apply_answer(facts, "S02", "yes, it fixed it")
        self.assertNotIn("line_fault", run_inference(facts))

    def test_extension_socket_alone_does_not_trigger_a_line_diagnosis(self):
        facts = new_facts()
        apply_answer(facts, "S08", "fine")
        self.assertNotIn("line_fault", run_inference(facts))

        facts = new_facts()
        apply_answer(facts, "S08", "no dial tone / noisy")
        results = run_inference(facts)
        self.assertIn("line_fault", results)
        self.assertEqual([rule["id"] for rule in results["line_fault"]["rules"]], ["R07"])
        self.assertNotIn("R22", [rule["id"] for rule in RULES])

    def test_r24_requires_a_positive_separate_modem_restart_answer(self):
        facts = new_facts()
        apply_answer(facts, "S23", "yes")
        self.assertIn("router_fault", run_inference(facts))

        for answer in ["no", "no separate modem", "don't know"]:
            facts = new_facts()
            apply_answer(facts, "S23", answer)
            self.assertNotIn("router_fault", run_inference(facts))

    def test_unsupported_development_cases_are_unscored(self):
        cases_by_id = {case["id"]: case for case in EVALUATION_CASES}
        self.assertIsNone(cases_by_id["RC06"]["expected"])
        self.assertIsNone(cases_by_id["RC11"]["expected"])

    def test_held_out_positive_cases_have_directly_mapped_answers(self):
        positives = [case for case in HELD_OUT_CASES if case["type"] == "positive"]
        self.assertEqual(len(positives), 11)
        self.assertTrue(all(len(case["answers"]) >= 2 for case in positives))
        self.assertTrue(all(case["expected"] is not None for case in positives))
        self.assertTrue(all(len(case["answers"]) >= 2 for case in COVERAGE_CASES))
        self.assertEqual({case["expected"] for case in COVERAGE_CASES}, {"account_issue"})
        self.assertTrue(all(len(case["answers"]) == 2 for case in positives if case["id"] in {"HO06", "HO10", "HO12"}))
        self.assertTrue(all(case["expected"] is not None for case in positives))

    def test_held_out_router_fault_has_directly_supported_outcome(self):
        case = next(case for case in HELD_OUT_CASES if case["id"] == "HO17")
        facts = new_facts()
        for question_id, answer in case["answers"].items():
            apply_answer(facts, question_id, answer)
        self.assertEqual(case["expected"], "router_fault")
        self.assertIn("router_fault", run_inference(facts))

    def test_held_out_password_case_has_directly_supported_outcome(self):
        case = next(case for case in HELD_OUT_CASES if case["id"] == "HO18")
        facts = new_facts()
        for question_id, answer in case["answers"].items():
            apply_answer(facts, question_id, answer)
        self.assertEqual(case["expected"], "wrong_password")
        self.assertIn("wrong_password", run_inference(facts))

    def test_held_out_account_issue_case_has_directly_supported_outcome(self):
        case = next(case for case in HELD_OUT_CASES if case["id"] == "HO19")
        facts = new_facts()
        for question_id, answer in case["answers"].items():
            apply_answer(facts, question_id, answer)
        self.assertEqual(case["expected"], "account_issue")
        self.assertIn("account_issue", run_inference(facts))

    def test_held_out_master_socket_line_fault_is_a_documented_miss(self):
        case = next(case for case in HELD_OUT_CASES if case["id"] == "HO13")
        facts = new_facts()
        for question_id, answer in case["answers"].items():
            apply_answer(facts, question_id, answer)
        self.assertEqual(case["expected"], "line_fault")
        self.assertEqual(run_inference(facts), {})

    def test_held_out_negative_controls_have_documented_mappings(self):
        controls = [case for case in HELD_OUT_CASES if case["type"] == "negative_control"]
        excluded_ids = [case["id"] for case in EXCLUDED_CASES]
        self.assertEqual(
            {case["id"] for case in controls},
            {"HO07", "HO08", "NC03", "NC04", "NC05", "NC06", "NC07", "NC08"}
        )
        self.assertEqual(sum(1 for case in controls if case.get("control_origin") == "source-derived"), 2)
        self.assertEqual(sum(1 for case in controls if case.get("control_origin") == "constructed"), 6)
        self.assertTrue(all(len(case["answers"]) >= 2 for case in controls))
        self.assertTrue(all(case["expected"] is None for case in controls))
        for case in controls:
            facts = new_facts()
            for question_id, answer in case["answers"].items():
                apply_answer(facts, question_id, answer)
            self.assertEqual(run_inference(facts), {}, case["id"])
        self.assertEqual(set(excluded_ids), {"HX01", "HX02", "HX03", "HX04", "HX05", "HO09", "HO11"})
        ambiguous = [case for case in HELD_OUT_CASES if case["id"] in {"HO09", "HO11"}]
        self.assertTrue(all(case["type"] == "excluded" for case in ambiguous))
        self.assertTrue(all(case["exclusion_reason"] for case in ambiguous))
        self.assertEqual(len(ambiguous), 2)
        self.assertTrue(all(case["reason"] for case in EXCLUDED_CASES))
        self.assertEqual(len(REFINEMENT_CASES), 2)
        self.assertTrue(all(case["result"] for case in REFINEMENT_CASES))


    def test_every_rule_fires_when_its_required_leaf_facts_are_present(self):
        derived_rules = {rule["derive"]: rule for rule in RULES if "derive" in rule}

        def expand_conditions(conditions, visiting=None):
            if visiting is None:
                visiting = set()
            expanded = {}
            for fact_name, expected in conditions.items():
                if fact_name in derived_rules:
                    self.assertNotIn(fact_name, visiting)
                    producer = derived_rules[fact_name]
                    self.assertEqual(producer.get("derive_value", True), expected)
                    expanded.update(expand_conditions(
                        producer["conditions"], visiting | {fact_name}
                    ))
                else:
                    expanded[fact_name] = expected
            return expanded

        def fired_rule_ids(results):
            fired = set()
            for details in results.values():
                fired.update(rule["id"] for rule in details["rules"])
                fired.update(rule["id"] for rule in details["derivations"])
            return fired

        for rule in RULES:
            facts = new_facts()
            facts.update(expand_conditions(rule["conditions"]))
            if rule["id"] == "R13":
                facts["device_fails_elsewhere"] = True
            if rule["id"] == "R25":
                facts["device_scope"] = "all_devices"
            self.assertIn(rule["id"], fired_rule_ids(run_inference(facts)), rule["id"])

    def test_every_rule_is_blocked_when_a_required_leaf_fact_is_unknown(self):
        derived_rules = {rule["derive"]: rule for rule in RULES if "derive" in rule}

        def expand_conditions(conditions, visiting=None):
            if visiting is None:
                visiting = set()
            expanded = {}
            for fact_name, expected in conditions.items():
                if fact_name in derived_rules:
                    self.assertNotIn(fact_name, visiting)
                    producer = derived_rules[fact_name]
                    self.assertEqual(producer.get("derive_value", True), expected)
                    expanded.update(expand_conditions(
                        producer["conditions"], visiting | {fact_name}
                    ))
                else:
                    expanded[fact_name] = expected
            return expanded

        def fired_rule_ids(results):
            fired = set()
            for details in results.values():
                fired.update(rule["id"] for rule in details["rules"])
                fired.update(rule["id"] for rule in details["derivations"])
            return fired

        for rule in RULES:
            leaf_facts = expand_conditions(rule["conditions"])
            facts = new_facts()
            facts.update(leaf_facts)
            if rule["id"] == "R13":
                facts["device_fails_elsewhere"] = True
            if rule["id"] == "R25":
                facts["device_scope"] = "all_devices"
            missing_fact = next(iter(leaf_facts))
            facts[missing_fact] = None
            self.assertFalse(rule_matches(rule, facts), rule["id"])
            self.assertNotIn(rule["id"], fired_rule_ids(run_inference(facts)), rule["id"])

    def test_question_pruning_keeps_required_questions_and_skips_blocked_paths(self):
        facts = new_facts()
        by_id = {question["id"]: question for question in QUESTIONS}
        self.assertTrue(question_is_relevant(by_id["S19"], facts))
        self.assertTrue(question_is_relevant(by_id["S06"], facts))

        apply_answer(facts, "S05", "all devices")
        self.assertFalse(question_is_relevant(by_id["S19"], facts))
        self.assertTrue(question_is_relevant(by_id["S06"], facts))

        apply_answer(facts, "S06", "neither works")
        self.assertFalse(question_is_relevant(by_id["S18"], facts))
        self.assertFalse(question_is_relevant(by_id["S22"], facts))

    def test_question_pruning_preserves_a_possible_device_diagnosis(self):
        facts = new_facts()
        by_id = {question["id"]: question for question in QUESTIONS}
        apply_answer(facts, "S05", "one device only")
        self.assertTrue(question_is_relevant(by_id["S19"], facts))
        apply_answer(facts, "S19", "fails everywhere")
        self.assertIn("device_fault", run_inference(facts))
        self.assertFalse(question_is_relevant(by_id["S19"], facts))

    def test_coverage_examples_are_not_included_in_scored_held_out_denominator(self):
        self.assertEqual(len(COVERAGE_CASES), 1)
        self.assertEqual(len(HELD_OUT_CASES), 21)
        self.assertTrue(all("limitations" in case for case in COVERAGE_CASES))

if __name__ == "__main__": unittest.main()

