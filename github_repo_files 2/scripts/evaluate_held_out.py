"""runs the variouss heldout positive cases and negative control."""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from facts import new_facts
from questions import apply_answer
from engine import run_inference
from cases.held_out_cases import CASES, EXCLUDED_CASES, COVERAGE_CASES


def evaluate_case(case):
    facts = new_facts()
    for question_id, answer in case["answers"].items():
        apply_answer(facts, question_id, answer)

    predicted = list(run_inference(facts).keys())
    no_diagnosis = len(predicted) == 0

    if case["type"] == "negative_control":
        false_positive = not no_diagnosis
        return {
            "id": case["id"],
            "type": case["type"],
            "control_origin": case.get("control_origin", "source-derived"),
            "mapped_question_count": len(case["answers"]),
            "lower_information": len(case["answers"]) < 3,
            "expected": None,
            "predicted": predicted,
            "false_positive": false_positive,
            "no_diagnosis": no_diagnosis,
            "status": "false_positive" if false_positive else "correct_no_diagnosis",
            "source": case["source"],
            "source_date": case["source_date"],
            "description": case["description"],
            "mapping": case["mapping"],
            "notes": case["notes"],
        }

    expected = case["expected"]
    expected_found = expected in predicted
    exact_match = predicted == [expected]
    additional = [item for item in predicted if item != expected]
    return {
        "id": case["id"],
        "type": case["type"],
        "control_origin": None,
        "mapped_question_count": len(case["answers"]),
        "lower_information": len(case["answers"]) < 3,
        "expected": expected,
        "predicted": predicted,
        "expected_diagnosis_found": expected_found,
        "exact_diagnosis_set_match": exact_match,
        "additional_diagnoses": additional,
        "no_diagnosis": no_diagnosis,
        "status": "exact_match" if exact_match else (
            "expected_found_with_additional_diagnoses" if expected_found else "missed_expected_diagnosis"
        ),
        "source": case["source"],
        "source_date": case["source_date"],
        "description": case["description"],
        "mapping": case["mapping"],
        "notes": case["notes"],
    }


def main():
    scored_case_definitions = [
        case for case in CASES if case["type"] in {"positive", "negative_control"}
    ]
    ambiguous_held_out_cases = [case for case in CASES if case["type"] == "excluded"]
    results = [evaluate_case(case) for case in scored_case_definitions]
    positive = [item for item in results if item["type"] == "positive"]
    negative_controls = [item for item in results if item["type"] == "negative_control"]

    coverage_results = []
    for case in COVERAGE_CASES:
        facts = new_facts()
        for question_id, answer in case["answers"].items():
            apply_answer(facts, question_id, answer)
        predicted = list(run_inference(facts).keys())
        coverage_results.append({
            "id": case["id"],
            "expected": case["expected"],
            "predicted": predicted,
            "mapped_question_count": len(case["answers"]),
            "source": case["source"],
            "source_date": case["source_date"],
            "description": case["description"],
            "mapping": case["mapping"],
            "limitations": case["limitations"],
            "scored": False,
        })

    from rules import DIAGNOSES
    diagnostic_class_coverage = {}
    for diagnosis_id in DIAGNOSES:
        scored_cases = [item for item in positive if item["expected"] == diagnosis_id]
        supplementary_cases = [item for item in coverage_results if item["expected"] == diagnosis_id]
        diagnostic_class_coverage[diagnosis_id] = {
            "scored_positive_cases": [item["id"] for item in scored_cases],
            "supplementary_unscored_sources": [item["id"] for item in supplementary_cases],
            "scored_positive_found": sum(1 for item in scored_cases if item["expected_diagnosis_found"]),
            "coverage_status": "scored positive evidence" if scored_cases else (
                "supplementary unscored source only" if supplementary_cases else "no case evidence"
            ),
        }

    true_positive = sum(1 for item in positive if not item["no_diagnosis"])
    false_negative = len(positive) - true_positive
    false_positive = sum(1 for item in negative_controls if not item["no_diagnosis"])
    true_negative = len(negative_controls) - false_positive
    sensitivity = (true_positive / (true_positive + false_negative)) if (true_positive + false_negative) else None
    specificity = (true_negative / (true_negative + false_positive)) if (true_negative + false_positive) else None
    source_controls = [item for item in negative_controls if item["control_origin"] == "source-derived"]
    constructed_controls = [item for item in negative_controls if item["control_origin"] == "constructed"]

    summary = {
        "scored_cases": len(results),
        "positive_cases": len(positive),
        "positive_expected_diagnoses_found": sum(1 for item in positive if item["expected_diagnosis_found"]),
        "positive_exact_diagnosis_set_matches": sum(1 for item in positive if item["exact_diagnosis_set_match"]),
        "positive_cases_with_additional_diagnoses": sum(1 for item in positive if item["additional_diagnoses"]),
        "positive_cases_with_no_diagnosis": sum(1 for item in positive if item["no_diagnosis"]),
        "negative_control_cases": len(negative_controls),
        "negative_control_false_positives": sum(1 for item in negative_controls if item["false_positive"]),
        "negative_controls_with_no_diagnosis": sum(1 for item in negative_controls if item["no_diagnosis"]),
        "negative_controls_by_origin": {
            "source_derived": {
                "count": len(source_controls),
                "true_negatives": sum(1 for item in source_controls if item["no_diagnosis"]),
                "false_positives": sum(1 for item in source_controls if not item["no_diagnosis"]),
            },
            "constructed": {
                "count": len(constructed_controls),
                "true_negatives": sum(1 for item in constructed_controls if item["no_diagnosis"]),
                "false_positives": sum(1 for item in constructed_controls if not item["no_diagnosis"]),
            },
        },
        "binary_confusion_matrix": {
            "true_positive": true_positive,
            "false_negative": false_negative,
            "false_positive": false_positive,
            "true_negative": true_negative,
            "rows": "actual class",
            "columns": "system output: one or more diagnoses versus no diagnosis",
        },
        "sensitivity": sensitivity,
        "specificity": specificity,
        "sensitivity_percent": round(sensitivity * 100, 2) if sensitivity is not None else None,
        "specificity_percent": round(specificity * 100, 2) if specificity is not None else None,
        "excluded_candidates": len(EXCLUDED_CASES),
        "ambiguous_held_out_candidates": len(ambiguous_held_out_cases),
        "supplementary_coverage_cases": len(coverage_results),
        "diagnostic_classes_with_scored_positive_cases": sum(
            1 for item in diagnostic_class_coverage.values() if item["scored_positive_cases"]
        ),
        "diagnostic_classes_with_any_source_coverage": sum(
            1 for item in diagnostic_class_coverage.values()
            if item["scored_positive_cases"] or item["supplementary_unscored_sources"]
        ),
    }

    output = {
        "evaluation_type": "fresh held out cases: positive incidents and negative controls",
        "summary": summary,
        "cases": results,
        "diagnostic_class_coverage": diagnostic_class_coverage,
        "supplementary_coverage_cases": coverage_results,
        "excluded_candidates": EXCLUDED_CASES,
        "ambiguous_held_out_cases": [
            {
                "id": case["id"],
                "source": case["source"],
                "source_date": case["source_date"],
                "reason": case["exclusion_reason"],
                "description": case["description"],
                "mapping": case["mapping"],
            }
            for case in ambiguous_held_out_cases
        ],
        "interpretation": "The binary confusion matrix treats a positive incident as detected when the system returns at least one diagnosis; expected diagnosis matching is reported separately and measures diagnostic-class performance. Specificity combines two source-derived negative incidents with six constructed boundary controls, which are also reported separately because constructed controls are not independent real-world incidents. HO09 and HO11 remain excluded because their final causes are not established. The selected sample is too small to support a general accuracy or population false-positive claim.",
    }

    with open(os.path.join(ROOT, "held_out_results.json"), "w", encoding="utf-8") as output_file:
        json.dump(output, output_file, indent=2)

    for item in results:
        predicted_text = ", ".join(item["predicted"]) if item["predicted"] else "None"
        if item["type"] == "positive":
            print(item["id"] + " | expected=" + item["expected"] + " | predicted=" + predicted_text + " | mapped=" + str(item["mapped_question_count"]) + " | " + item["status"])
        else:
            print(item["id"] + " | negative control | predicted=" + predicted_text + " | mapped=" + str(item["mapped_question_count"]) + " | " + item["status"])

    print("")
    print("Scored cases: " + str(summary["scored_cases"]))
    print("Positive cases: " + str(summary["positive_cases"]))
    print("Positive expected diagnoses found: " + str(summary["positive_expected_diagnoses_found"]) + "/" + str(summary["positive_cases"]))
    print("Positive exact diagnosis-set matches: " + str(summary["positive_exact_diagnosis_set_matches"]) + "/" + str(summary["positive_cases"]))
    print("Positive cases with no diagnosis: " + str(summary["positive_cases_with_no_diagnosis"]))
    print("Negative controls: " + str(summary["negative_control_cases"]))
    print("Negative-control false positives: " + str(summary["negative_control_false_positives"]))
    print("Binary confusion matrix: TP=" + str(true_positive) + ", FN=" + str(false_negative) + ", FP=" + str(false_positive) + ", TN=" + str(true_negative))
    print("Sensitivity: " + (str(round(sensitivity * 100, 2)) + "%" if sensitivity is not None else "not available"))
    print("Specificity: " + (str(round(specificity * 100, 2)) + "%" if specificity is not None else "not available"))
    print("Source-derived controls: " + str(len(source_controls)) + " (" + str(sum(1 for item in source_controls if item["no_diagnosis"])) + " correctly rejected)")
    print("Constructed controls: " + str(len(constructed_controls)) + " (" + str(sum(1 for item in constructed_controls if item["no_diagnosis"])) + " correctly rejected)")
    print("Excluded candidates: " + str(summary["excluded_candidates"]))
    print("Ambiguous held-out candidates excluded: " + str(summary["ambiguous_held_out_candidates"]))
    print("Supplementary unscored class sources: " + str(summary["supplementary_coverage_cases"]))
    for case in ambiguous_held_out_cases:
        print(case["id"] + " | excluded as ambiguous | " + case["exclusion_reason"])
    print("Diagnostic classes with scored positive cases: " + str(summary["diagnostic_classes_with_scored_positive_cases"]) + "/8")
    print("Diagnostic classes with any source coverage: " + str(summary["diagnostic_classes_with_any_source_coverage"]) + "/8")
    print("\nCoverage by diagnosis:")
    for diagnosis_id, coverage in diagnostic_class_coverage.items():
        scored_text = ", ".join(coverage["scored_positive_cases"]) or "none"
        supplementary_text = ", ".join(coverage["supplementary_unscored_sources"]) or "none"
        print(diagnosis_id + " | scored=" + scored_text + " | supplementary=" + supplementary_text)


if __name__ == "__main__":
    main()
