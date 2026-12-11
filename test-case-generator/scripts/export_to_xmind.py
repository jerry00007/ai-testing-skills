#!/usr/bin/env python3
"""
Test Case Generator - XMind Export Module
Exports generated test cases to XMind mind map format for visual test case organization
"""

from pathlib import Path
from tempfile import TemporaryDirectory

import xmind
from xmind.core.markerref import MarkerId
from typing import List, Dict

def export_to_xmind(test_cases: List[Dict], output_file: str = "test_cases.xmind"):
    """
    Export test cases to XMind mind map format
    
    Args:
        test_cases: List of test case dictionaries
        output_file: Output XMind file path
    
    Returns:
        str: Success message
    """
    
    target = Path(output_file)
    with TemporaryDirectory(dir=target.parent) as directory:
        scratch = Path(directory) / target.name
        workbook = xmind.load(str(scratch))
        sheet = workbook.getPrimarySheet()
        sheet.setTitle("测试用例")
        root = sheet.getRootTopic()
        root.setTitle("测试用例")

        modules = {}
        features = {}
        for tc in test_cases:
            module = tc.get("module", "通用")
            feature = tc.get("feature", "")
            if module not in modules:
                modules[module] = root.addSubTopic()
                modules[module].setTitle(module)
            parent = modules[module]
            if feature and feature != module:
                key = (module, feature)
                if key not in features:
                    features[key] = parent.addSubTopic()
                    features[key].setTitle(feature)
                parent = features[key]

            topic = parent.addSubTopic()
            case_id = tc.get("case_id") or tc.get("id", "TC")
            topic.setTitle(f"{case_id}: {tc.get('name', '未命名')}")
            steps = tc.get("steps", "")
            if isinstance(steps, (list, tuple)):
                steps = "\n".join(map(str, steps))
            topic.setPlainNotes(
                f"Des：\n{steps}\n\n种子数据：{tc.get('seed_data', '')}"
                f"\n规则编号：{tc.get('rule_id', '')}\n预期：{tc.get('expected', '')}"
            )
            priority = tc.get("priority", "")
            marker = {
                "P0": "priority-1", "Critical": "priority-1",
                "P1": "priority-2", "High": "priority-2",
                "P2": "priority-3", "Medium": "priority-3",
                "P3": "priority-4", "Low": "priority-4",
            }.get(priority)
            if marker:
                topic.addMarker(marker)
            status = str(tc.get("status", "")).upper()
            flag = {"PASS": MarkerId.flagGreen, "FAIL": MarkerId.flagRed,
                    "IN PROGRESS": MarkerId.flagYellow}.get(status)
            if flag:
                topic.addMarker(flag)

        xmind.save(workbook)
        scratch.replace(target)
    return f"✅ Successfully exported {len(test_cases)} test cases to {output_file}"


if __name__ == "__main__":
    # Example usage
    test_cases = [
        {
            'id': 'TC001',
            'module': 'Authentication',
            'feature': 'Login',
            'name': 'Valid Login',
            'description': 'Test user login with valid credentials',
            'steps': '1. Navigate to login\n2. Enter username\n3. Enter password\n4. Click login',
            'expected': 'User logged in successfully',
            'priority': 'Critical',
            'status': 'Not Run'
        },
        {
            'id': 'TC002',
            'module': 'Authentication',
            'feature': 'Login',
            'name': 'Invalid Password',
            'description': 'Test login with invalid password',
            'steps': '1. Navigate to login\n2. Enter username\n3. Enter wrong password\n4. Click login',
            'expected': 'Error message displayed',
            'priority': 'High',
            'status': 'Pass'
        }
    ]
    
    result = export_to_xmind(test_cases, "example_test_cases.xmind")
    print(result)
