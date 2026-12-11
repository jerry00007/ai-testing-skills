# API 执行脚本模板

复用本技能的 `scripts/api_runner.py`。以下模板从生成的用例读取 HTTP 预期和 JSON 字段预期。用例可断言 2xx、4xx 或 5xx，传输异常记为 ERROR。字段缺失与显式 null 分开判断。运行结果按用例汇总，退出码为 0（全部通过）、1（有失败）、2（执行错误或零用例）。

```python
import json
from pathlib import Path

from api_runner import exit_code, export_excel, run_suite

cases = [
    {
        "case_id": "TC-API-001",
        "rule_id": "R-001",
        "expected": {"http_status": 400, "json_fields": {"code": "PARAM_MISSING"}},
    },
]


def main(send, output_dir, export=False):
    # send(case) 由项目提供，离线使用固定响应，实跑仅使用已准入的环境和业务动作。
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact = run_suite(cases, send, output_dir / "run.json")
    print(json.dumps(artifact["counts"], ensure_ascii=False))
    if export:
        export_excel(artifact, output_dir / "results.xlsx")
    return exit_code(artifact)
```

使用单独的运行目录保存首次执行与复跑结果。保留脱敏响应证据和环境、被测提交、用例版本。HTTP 4xx/5xx 也必须返回响应对象，传输层保持 TLS 校验。比对、排序或嵌套结构使用项目自定义断言，并把断言明细和最终状态写入同一条结果。
