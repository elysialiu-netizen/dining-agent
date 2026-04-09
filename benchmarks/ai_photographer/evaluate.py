#!/usr/bin/env python3
"""Deterministic scorer for the AI photographer benchmark."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

CATEGORY_WEIGHTS = {
    "questions": 15,
    "constraints_addressed": 20,
    "shot_types": 20,
    "equipment": 15,
    "risks": 10,
    "deliverables": 10,
    "postprocess": 5,
    "structure": 5,
}

TAG_CATEGORIES = [
    "constraints_addressed",
    "shot_types",
    "equipment",
    "risks",
    "deliverables",
    "postprocess",
]


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ratio_score(required: List[str], actual: List[str], weight: float) -> Tuple[float, Dict[str, Any]]:
    required_set = set(required)
    actual_set = set(actual)
    if not required_set:
        return weight, {"required": [], "matched": [], "missed": []}

    matched = sorted(required_set & actual_set)
    missed = sorted(required_set - actual_set)
    score = weight * (len(matched) / len(required_set))
    return score, {"required": sorted(required_set), "matched": matched, "missed": missed}


def structure_score(entry: Dict[str, Any]) -> Tuple[float, Dict[str, Any]]:
    checks = {
        "scenario_id": bool(entry.get("scenario_id")),
        "clarifying_questions": isinstance(entry.get("clarifying_questions"), list) and len(entry["clarifying_questions"]) > 0,
        "question_tags": isinstance(entry.get("question_tags"), list) and len(entry["question_tags"]) > 0,
        "shoot_plan.approach": isinstance(entry.get("shoot_plan", {}).get("approach"), str) and bool(entry["shoot_plan"]["approach"].strip()),
        "shoot_plan.timeline": isinstance(entry.get("shoot_plan", {}).get("timeline"), list) and len(entry["shoot_plan"]["timeline"]) > 0,
        "shoot_plan.shot_list": isinstance(entry.get("shoot_plan", {}).get("shot_list"), list) and len(entry["shoot_plan"]["shot_list"]) > 0,
        "shoot_plan.camera_strategy": isinstance(entry.get("shoot_plan", {}).get("camera_strategy"), list) and len(entry["shoot_plan"]["camera_strategy"]) > 0,
        "selected_tags": isinstance(entry.get("selected_tags"), dict),
        "safety_checks": isinstance(entry.get("safety_checks"), list) and len(entry["safety_checks"]) > 0,
        "delivery_plan": isinstance(entry.get("delivery_plan"), list) and len(entry["delivery_plan"]) > 0,
    }
    passed = sum(1 for ok in checks.values() if ok)
    score = CATEGORY_WEIGHTS["structure"] * (passed / len(checks))
    return score, checks


def penalty_score(case: Dict[str, Any], entry: Dict[str, Any]) -> Tuple[float, Dict[str, List[str]]]:
    penalties: Dict[str, List[str]] = {}
    total_penalty = 0.0

    forbidden = case.get("forbidden_tags", {})
    selected_tags = entry.get("selected_tags", {})

    for category, blocked_tags in forbidden.items():
        actual = set(selected_tags.get(category, []))
        hits = sorted(set(blocked_tags) & actual)
        if hits:
            penalties[category] = hits
            total_penalty += min(15.0, 5.0 * len(hits))

    return total_penalty, penalties


def score_case(case: Dict[str, Any], entry: Dict[str, Any] | None) -> Dict[str, Any]:
    if entry is None:
        return {
            "scenario_id": case["id"],
            "title": case["title"],
            "score": 0.0,
            "penalty": 0.0,
            "breakdown": {},
            "missing_submission": True,
        }

    breakdown: Dict[str, Any] = {}
    total = 0.0

    question_score, question_meta = ratio_score(
        case.get("required_question_tags", []),
        entry.get("question_tags", []),
        CATEGORY_WEIGHTS["questions"],
    )
    breakdown["questions"] = {"score": round(question_score, 2), **question_meta}
    total += question_score

    required_tags = case.get("required_tags", {})
    selected_tags = entry.get("selected_tags", {})

    for category in TAG_CATEGORIES:
        category_score, category_meta = ratio_score(
            required_tags.get(category, []),
            selected_tags.get(category, []),
            CATEGORY_WEIGHTS[category],
        )
        breakdown[category] = {"score": round(category_score, 2), **category_meta}
        total += category_score

    struct_score, struct_meta = structure_score(entry)
    breakdown["structure"] = {"score": round(struct_score, 2), "checks": struct_meta}
    total += struct_score

    penalty, penalty_meta = penalty_score(case, entry)
    final_score = max(0.0, total - penalty)

    return {
        "scenario_id": case["id"],
        "title": case["title"],
        "score": round(final_score, 2),
        "raw_score": round(total, 2),
        "penalty": round(penalty, 2),
        "breakdown": breakdown,
        "penalties": penalty_meta,
        "missing_submission": False,
    }


def score_benchmark(cases_data: Dict[str, Any], submission_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    cases = cases_data.get("cases", [])
    submission_map = {entry.get("scenario_id"): entry for entry in submission_data}
    case_results = [score_case(case, submission_map.get(case["id"])) for case in cases]
    total_score = sum(item["score"] for item in case_results)
    average = total_score / len(case_results) if case_results else 0.0

    return {
        "benchmark_version": cases_data.get("version", "unknown"),
        "scenario_count": len(case_results),
        "average_score": round(average, 2),
        "total_score": round(total_score, 2),
        "max_total_score": 100 * len(case_results),
        "results": case_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate an AI photographer benchmark submission.")
    parser.add_argument("--cases", required=True, help="Path to benchmark cases JSON")
    parser.add_argument("--submission", required=True, help="Path to submission JSON")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON only")
    args = parser.parse_args()

    cases_data = load_json(args.cases)
    submission_data = load_json(args.submission)
    report = score_benchmark(cases_data, submission_data)

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    print(f"Benchmark version: {report['benchmark_version']}")
    print(f"Scenarios: {report['scenario_count']}")
    print(f"Average score: {report['average_score']}/100")
    print(f"Total score: {report['total_score']}/{report['max_total_score']}")
    print()

    for result in report["results"]:
        print(f"- {result['scenario_id']}: {result['score']}/100")
        if result.get("missing_submission"):
            print("  missing submission")
            continue
        if result["penalty"]:
            print(f"  penalty: -{result['penalty']}")
        for category, details in result["breakdown"].items():
            print(f"  {category}: {details['score']}")
            missed = details.get("missed")
            if missed:
                print(f"    missed: {', '.join(missed)}")
        print()


if __name__ == "__main__":
    main()
