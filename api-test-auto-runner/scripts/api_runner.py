"""Execute contract assertions and derive every output from the same case results."""

import json
from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4

import requests


def run_case(case, send):
    """The caller supplies an approved transport or an offline fixture."""
    expected = case["expected"]
    result = {
        "case_id": case["case_id"],
        "rule_id": case["rule_id"],
        "expected": expected,
        "actual": None,
    }
    try:
        response = send(case)
    except requests.RequestException as error:
        return dict(result, status="ERROR", reason=type(error).__name__)

    try:
        body = response.json()
    except ValueError:
        body = None

    actual_fields = {}
    mismatches = []
    if response.status_code != expected["http_status"]:
        mismatches.append("http_status")

    for field, value in expected.get("json_fields", {}).items():
        if not isinstance(body, dict) or field not in body:
            mismatches.append(f"missing:{field}")
            continue
        actual_fields[field] = body[field]
        if type(body[field]) is not type(value) or body[field] != value:
            mismatches.append(field)

    result["actual"] = {"http_status": response.status_code, "json_fields": actual_fields}
    return dict(result, status="FAIL" if mismatches else "PASS", mismatches=mismatches)


def run_suite(cases, send, output):
    run_id = uuid4().hex
    cases = list(cases)
    if len({case["case_id"] for case in cases}) != len(cases):
        raise ValueError("Duplicate case_id")
    for case in cases:
        if not case["case_id"] or not case["rule_id"] or type(case["expected"]["http_status"]) is not int:
            raise ValueError("Each case requires case_id, rule_id and an integer expected HTTP status")
    results = [run_case(case, send) for case in cases]
    for index, result in enumerate(results):
        result["evidence_ref"] = f"{output.name}#/results/{index}"

    counts = dict(Counter(row["status"] for row in results))
    artifact = {
        "run_id": run_id,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "counts": counts,
        "results": results,
    }
    output.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def exit_code(artifact):
    counts = artifact["counts"]
    if not artifact["results"] or counts.get("ERROR"):
        return 2
    return int(bool(counts.get("FAIL")))


def export_excel(artifact, output):
    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "测试结果"
    fields = ("case_id", "rule_id", "status", "expected", "actual", "evidence_ref")
    sheet.append(("run_id", *fields))
    for row in artifact["results"]:
        values = [artifact["run_id"]]
        values.extend(
            json.dumps(row[field], ensure_ascii=False)
            if isinstance(row[field], dict) else row[field]
            for field in fields
        )
        sheet.append(values)
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    workbook.save(output)
