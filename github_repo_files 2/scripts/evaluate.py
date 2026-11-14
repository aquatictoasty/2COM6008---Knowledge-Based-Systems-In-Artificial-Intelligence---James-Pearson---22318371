"""evaluates the sourced and synthetic cases using the interactive question mapping."""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from facts import new_facts
from questions import apply_answer
from engine import run_inference
from cases.cases import CASES


def evaluate_case(case):
    facts = new_facts()
    for question_id, answer in case["answers"].items():
        apply_answer(facts, question_id, answer)

    predictions = list(run_inference(facts).keys())
    expected = case["expected"]

    if expected is None:
        status = "unscored"
        expected_found = None
        exact_match = None
        additional_diagnoses = predictions
    else:
        expected_found = expected in predictions
        exact_match = predictions == [expected]
        additional_diagnoses = [item for item in predictions if item != expected]
        if exact_match:
            status = "exact_match"
        elif expected_found:
            status = "expected_found_with_additional_diagnoses"
        else:
            status = "missed_expected_diagnosis"

    return {
        "id": case["id"],
        "type": case["type"],
        "expected": expected,
        "predicted": predictions,
        "expected_found": expected_found,
        "exact_match": exact_match,
        "additional_diagnoses": additional_diagnoses,
        "no_diagnosis": len(predictions) == 0,
        "status": status,
        "notes": case["notes"],
    }


def summarise_group(results, group_type):
    group = [item for item in results if item["type"] == group_type]
    scored = [item for item in group if item["expected"] is not None]
    return {
        "cases": len(group),
        "scored": len(scored),
        "unscored": len(group) - len(scored),
        "expected_found": sum(1 for item in scored if item["expected_found"]),
        "exact_matches": sum(1 for item in scored if item["exact_match"]),
        "cases_with_additional_diagnoses": sum(1 for item in scored if item["additional_diagnoses"]),
        "no_diagnosis": sum(1 for item in scored if item["no_diagnosis"]),
    }


def main():
    results = [evaluate_case(case) for case in CASES]
    scored = [item for item in results if item["expected"] is not None]
    expected_found = sum(1 for item in scored if item["expected_found"])
    exact_matches = sum(1 for item in scored if item["exact_match"])
    with_additional = sum(1 for item in scored if item["additional_diagnoses"])

    for result in results:
        predicted = ", ".join(result["predicted"]) if result["predicted"] else "None"
        print(
            result["id"] + " | " + result["type"] + " | expected=" +
            str(result["expected"]) + " | predicted=" + predicted +
            " | " + result["status"]
        )

    summary = {
        "cases": len(results),
        "scored": len(scored),
        "unscored": len(results) - len(scored),
        "expected_diagnosis_found": expected_found,
        "expected_diagnosis_rate": expected_found / len(scored) if scored else 0.0,
        "exact_diagnosis_set_matches": exact_matches,
        "exact_diagnosis_set_rate": exact_matches / len(scored) if scored else 0.0,
        "cases_with_additional_diagnoses": with_additional,
        "no_diagnosis": sum(1 for item in scored if item["no_diagnosis"]),
        "by_type": {
            "real": summarise_group(results, "real"),
            "synthetic": summarise_group(results, "synthetic"),
        },
    }

    print("")
    print("Cases: " + str(summary["cases"]))
    print("Scored cases: " + str(summary["scored"]))
    print("Unscored cases: " + str(summary["unscored"]))
    print("Expected diagnosis found: " + str(expected_found) + "/" + str(len(scored)))
    print("Exact diagnosis-set matches: " + str(exact_matches) + "/" + str(len(scored)))
    print("Scored cases with additional diagnoses: " + str(with_additional))
    print("Scored cases with no diagnosis: " + str(summary["no_diagnosis"]))
    for group_name, group in summary["by_type"].items():
        print(
            group_name.capitalize() + ": " + str(group["scored"]) + " scored, " +
            str(group["expected_found"]) + " expected diagnoses found, " +
            str(group["exact_matches"]) + " exact diagnosis-set matches, " +
            str(group["cases_with_additional_diagnoses"]) + " with additional diagnoses, " +
            str(group["no_diagnosis"]) + " with no diagnosis, " +
            str(group["unscored"]) + " unscored"
        )

    output_path = os.path.join(ROOT, "results.json")
    with open(output_path, "w", encoding="utf-8") as output_file:
        json.dump({"summary": summary, "cases": results}, output_file, indent=2)


if __name__ == "__main__":
    main()
