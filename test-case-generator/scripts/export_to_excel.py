#!/usr/bin/env python3
"""Export the shared case data to the team's single-sheet execution ledger."""

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


def export_to_excel(test_cases, output_file="test_cases.xlsx"):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "用例台账"
    columns = [
        ("编号", 18), ("一级模块", 18), ("测试点", 30), ("Des 步骤", 50),
        ("预期", 44), ("种子数据", 28), ("优先级", 12),
        ("评审结论(过改删待定案)", 23), ("执行结果", 15), ("备注", 35),
    ]
    sheet.append([label for label, _ in columns])
    for cell, (_, width) in zip(sheet[1], columns):
        cell.font = Font(bold=True)
        sheet.column_dimensions[cell.column_letter].width = width

    for case in test_cases:
        steps = case.get("steps", "")
        if isinstance(steps, (list, tuple)):
            steps = "\n".join(map(str, steps))
        priority = case.get("priority", "")
        priority = {"Critical": "P0", "High": "P1", "Medium": "P2", "Low": "P3"}.get(priority, priority)
        expected = case.get("expected", "")
        rule_id = case.get("rule_id")
        if rule_id and str(rule_id) not in str(expected):
            expected = f"[{rule_id}] {expected}"
        sheet.append([
            case.get("case_id") or case.get("id", ""), case.get("module", ""),
            case.get("name", ""), steps, expected, case.get("seed_data", ""),
            priority, case.get("review", ""), case.get("status", "Not Run"),
            case.get("notes") or case.get("description", ""),
        ])
        for cell in sheet[sheet.max_row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if isinstance(cell.value, str):
                cell.data_type = "s"
            if case.get("regression"):
                cell.fill = PatternFill("solid", fgColor="F0E9D8")

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    workbook.save(output_file)
    return f"✅ Successfully exported {len(test_cases)} test cases to {output_file}"


if __name__ == "__main__":
    # Example usage
    example_test_cases = [
        {
            'id': 'TC001',
            'module': 'Authentication',
            'feature': 'Login',
            'name': 'Valid User Login',
            'description': 'Verify user can login with valid credentials',
            'preconditions': 'User account exists',
            'steps': '1. Navigate to login\n2. Enter valid username\n3. Enter valid password\n4. Click login',
            'expected': 'User redirected to dashboard',
            'priority': 'Critical',
            'status': 'Not Run',
            'assignee': 'QA Team',
            'method': 'Equivalence Partitioning'
        }
    ]
    
    print(export_to_excel(example_test_cases, 'example_test_cases.xlsx'))
