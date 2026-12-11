"""Offline regressions for the common QA workflow."""

from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from openpyxl import load_workbook
import requests

ROOT = Path(__file__).resolve().parents[1]


def source_module(relative):
    spec = importlib.util.spec_from_file_location(Path(relative).stem, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = source_module("api-test-auto-runner/scripts/api_runner.py")
excel = source_module("test-case-generator/scripts/export_to_excel.py")
release = source_module("test-result-analysis/scripts/release_gate.py")
xmind = source_module("test-case-generator/scripts/export_to_xmind.py")


class CommonWorkflows(unittest.TestCase):
    def test_http_contract_outcomes_and_export_agree(self):
        case = {"case_id": "TC-1", "rule_id": "R-1",
                "expected": {"http_status": 400, "json_fields": {"code": "REQUIRED"}}}
        scenarios = [
            (Mock(return_value=Mock(status_code=400, json=lambda: {"code": "REQUIRED"})), "PASS", 0),
            (Mock(return_value=Mock(status_code=400, json=lambda: {"code": "WRONG"})), "FAIL", 1),
            (Mock(return_value=Mock(status_code=400, json=lambda: {})), "FAIL", 1),
            (Mock(side_effect=requests.Timeout), "ERROR", 2),
        ]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for send, status, code in scenarios:
                with self.subTest(status=status, transport=send):
                    artifact = runner.run_suite([case], send, root / "run.json")
                    saved = json.loads((root / "run.json").read_text())
                    self.assertEqual(saved["counts"], {status: 1})
                    self.assertEqual(saved["results"][0]["status"], status)
                    self.assertEqual(saved["results"][0]["rule_id"], "R-1")
                    self.assertEqual(runner.exit_code(artifact), code)
                    runner.export_excel(artifact, root / "run.xlsx")
                    workbook = load_workbook(root / "run.xlsx")
                    self.assertEqual(workbook.active["D2"].value, status)
                    workbook.close()

    def test_duplicate_case_ids_are_detected_before_transport(self):
        case = {"case_id": "same"}
        send = Mock()
        with TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                runner.run_suite([case, case], send, Path(directory) / "run.json")
        send.assert_not_called()

    def test_excel_and_xmind_regeneration(self):
        old = {"case_id": "TC-1", "name": "旧标题", "module": "a_b", "feature": "字段",
               "steps": ["1. 查详情", "2. 核对字段"], "priority": "P0",
               "status": "FAIL", "expected": "业务码正确", "rule_id": "R-1"}
        new = dict(old, name="新标题")
        removed = dict(old, case_id="TC-2")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            xmind_path = root / "cases.xmind"
            excel_path = root / "cases.xlsx"
            xmind.export_to_xmind([old, removed], str(xmind_path))
            xmind.export_to_xmind([new], str(xmind_path))
            excel.export_to_excel([new], str(excel_path))
            with ZipFile(xmind_path) as archive:
                tree = ET.fromstring(archive.read("content.xml"))
            self.assertEqual([topic.text for topic in tree.findall(".//{*}title")
                              if topic.text and topic.text.startswith("TC-")], ["TC-1: 新标题"])
            self.assertIn("priority-1", [marker.get("marker-id")
                                         for marker in tree.findall(".//{*}marker-ref")])
            workbook = load_workbook(excel_path)
            self.assertEqual(workbook.sheetnames, ["用例台账"])
            sheet = workbook.active
            self.assertEqual([sheet[cell].value for cell in ("A2", "C2", "E2", "G2", "I2")],
                             ["TC-1", "新标题", "[R-1] 业务码正确", "P0", "FAIL"])
            workbook.close()

    def test_loader_keeps_folded_descriptions(self):
        document = (ROOT / "AGENTS.md").read_text()
        code = document.split("```python\n", 1)[1].split("```", 1)[0]
        namespace = {}
        exec(code, namespace)
        namespace["MASTER"] = ROOT
        index = namespace["skill_index"]()
        self.assertIn("code-review: 企业级代码审查框架", index)
        self.assertIn("test-case-generator: Generate comprehensive test cases", index)

    def test_missing_required_result_blocks_release(self):
        policy = {"version": "v1", "required_case_ids": ["TC-required"]}
        passed = [{"case_id": f"TC-{i}", "status": "PASS", "evidence_ref": f"run.json#/{i}"}
                  for i in range(99)]
        result = release.evaluate_release(policy, passed)
        self.assertEqual(result["verdict"], "No-Go")
        self.assertEqual(result["blockers"], [{"item": "case:TC-required", "reason": "NOT_RUN"}])
        passed.append({"case_id": "TC-required", "status": "PASS"})
        self.assertEqual(release.evaluate_release(policy, passed)["verdict"], "No-Go")
        passed[-1]["evidence_ref"] = "run.json#/99"
        self.assertEqual(release.evaluate_release(policy, passed)["verdict"], "Go")

    def test_release_waiver_expires(self):
        policy = {"version": "v1", "required_case_ids": ["TC-required"]}
        waiver = {"case:TC-required": {
            "approved_by": "QA lead", "reason": "Approved scope exception",
            "expires_at": "2026-12-12T00:00:00Z",
        }}
        for day, verdict in [(11, "Conditional Go"), (12, "No-Go")]:
            result = release.evaluate_release(
                policy, [], approved_waivers=waiver, now=datetime(2026, 12, day, tzinfo=timezone.utc)
            )
            self.assertEqual(result["verdict"], verdict)

    def test_scoring_example_adds_up(self):
        rubric = (ROOT / "requirement-review/references/scoring-rubric.md").read_text()
        example = rubric.split("## 评分表输出格式", 1)[1]
        printed = int(re.search(r"总分: (\d+)", example)[1])
        scores = re.findall(r"^\| [^|]+ \| \d+ \| (\d+) \|", example, re.M)
        self.assertEqual(len(scores), 7)
        self.assertEqual(sum(map(int, scores)), printed)
