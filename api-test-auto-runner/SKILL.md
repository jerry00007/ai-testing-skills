---
name: api-test-auto-runner
description: >-
  根据明确的接口或 API 契约生成并执行测试脚本，保留 HTTP 和业务字段断言，
  输出结构化结果、Excel 与 Markdown。用户要求“测这个接口”或明确要求从 PRD 和
  API 生成并执行脚本时使用。已有测试入口或 CI 日志交给 test-result-analysis。
---

# API Test Auto-Runner

## Overview

Automate the full API testing lifecycle: generate executable test scripts from requirements, auto-execute, analyze results, diagnose failures, and output reports. The core differentiator from other test skills is **automatic execution + result analysis + bug diagnosis**.

## When to Use

Trigger when:
- User provides PRD/requirement doc + API endpoint and asks for testing
- User identifies an API and requests new API cases or execution
- User wants automated testing with execution and report output
- User has test cases but wants them executed automatically with analysis

## Prerequisites (MUST verify before starting)

| Prerequisite | How to Check | If Missing |
|---|---|---|
| API endpoint URL | Ask user or extract from context | MUST ask user |
| Response structure | Prefer the contract, existing fixtures or a redacted recording | Collect an approved read-only sample if needed |
| Python3 + requests available | `python3 -c "import requests"` | `pip3 install requests` |
| Test environment accessible | Ping the API host | Warn user |

## Workflow (6 Phases - STRICTLY SEQUENTIAL)

### Phase 1: Context Gathering (MANDATORY FIRST)

**Objective**: Understand the API, requirements, and existing patterns.

**Steps**:
1. Read the requirement document (PRD/docx/text)
2. Extract API endpoint, parameters, and expected behavior
3. 任何发包前先核对环境、业务动作、数据归属与副作用。已有契约、录制响应或 fixture 足够时直接用离线样本。
4. 业务只读且有执行授权时可发样本请求。写入或副作用未知时禁止探查发包，先完成测试数据隔离、前置检查、幂等与恢复核验。共享环境真实订单的出票、支付、通知不得执行。
5. 从契约确定断言，用实际响应定位证据。只有已有测试或 CI 结果时，走现有测试入口或结果分析。

### Phase 2: Test Script Generation

**Objective**: Generate an executable Python test script.

复用 `scripts/api_runner.py` 与 `references/test-script-template.md`。每个用例记录 `case_id`、`rule_id`、输入和明确的 HTTP／业务字段预期。按已确认契约和风险覆盖分支。复用项目已有参数配置；专项接口适用原有参数参考。

先离线验证负向响应、字段缺失和网络错误。终端、Excel、退出码均从同一份 run.json 读取。证据仅保存脱敏数据，首次运行和复跑分别归档。

**受约束执行闭环（v16 借鉴大猫）— 写进脚本的强制守则**:

自动化执行不是"跑脚本"，是**重置 → 观察 → 执行 → 评估 → 恢复**五段闭环。核心转变：自动化从「完成操作」变成「验证结果」。没有闭环的自动化 = 残留起点 + 假成功 + 盲目重跑。

| 段 | 脚本内落法（MANDATORY） |
|---|---|
| **重置 Reset** | 每个写操作用例执行前记录前置状态（入口、账号、关键数据版本）；**恢复证据不完整时禁止执行写操作**（跳过并标记 SKIPPED-NO-RESET） |
| **观察 Observe** | 断言不只看 HTTP 200：状态码 + 业务返回码 + 关键业务字段三者联合断言——单一信号会"页面假成功" |
| **执行 Execute** | **写操作用唯一业务键**（幂等键/查询条件中带唯一标识），重复运行不产生重复数据；一次执行只承载一个业务意图 |
| **评估 Assess** | 断言失败不中断后续用例（逐例捕获、独立判定），pass/fail 计数由确定性规则统计，不靠模型读输出猜 |
| **恢复 Recover** | 脚本自动重试仅限「瞬时错误 + 状态明确 + 动作可重复」三条件齐备（如 connection-reset）；数据污染类失败禁止自动重试，标记 DATA-POLLUTED 等人工介入 |

**Anti-closed-loop check**: 生成的脚本若缺少上述任一段（如写用例无幂等键、失败盲目重跑），视为脚本缺陷，必须修完再进 Phase 3。

### Phase 3: Auto Execution

**Objective**: Run only the requested and approved scope.

**Steps**:
1. Save the script to the project directory
2. 已完成 Phase 1 准入且用户要求实跑时执行，其余使用离线验证并注明范围。
3. Capture full output
4. If script has syntax/import errors → fix and re-run (max 3 attempts)
5. If all executed cases pass and coverage is complete → proceed to Phase 5

**Error handling for script bugs**:
```
If SyntaxError → fix the syntax, re-run
If ModuleNotFoundError → pip3 install the module, re-run
If ConnectionError → warn user about environment, continue with partial results
If TypeError/AttributeError → verify fixture and parser; preserve the original assertion and first result
```

**Max retry count**: 3. After 3 failures, report the script error and ask user for help.

### Phase 4: Result Analysis & Bug Diagnosis

**Objective**: Analyze test results using three-musketeers methodology and classify failures.

**Load three-musketeers skill** for structured analysis. For each failure:

#### Step 1: Classify Failure Type

| Failure Type | Signature | Action |
|---|---|---|
| **Script Bug** | AssertionError with wrong expected value, TypeError in parsing logic | Fix script, re-run |
| **API Change** | Response field renamed/removed, structure changed | Compare with the agreed contract; preserve the failure unless a versioned contract authorizes the change |
| **Product Bug** | API returns incorrect data, missing fields, wrong values | Report as bug to developer |
| **Environment Issue** | Timeout, connection refused, 500 errors | Report infra issue |
| **Test Design Gap** | Unclear requirement, ambiguous expected value | Flag for PM clarification |

#### Step 2: Three-Musketeers Analysis (for Product Bugs only)

Apply structured analysis:
- **Product Expert**: Is this a business logic error? Does it affect user scenarios?
- **Architect**: Is this a data flow issue? Architecture limitation?
- **QA Expert**: Is this reproducible? What's the severity? Related edge cases?

#### Step 3: Diagnosis Decision Tree

```
Failure detected
├── 批量失败? → 先排环境 → 网络问题（连通性/超时/DNS）→ 修复后重跑
├── Script crashes? → Fix script → Re-run (Phase 3)
├── Assertion wrong? → Check contract and fixture → Change expectations only with a confirmed source
│   （注意排除 Content-Type 解析问题与变量未注入，二者常伪装成"断言有误"）
├── API response unexpected? 
│   ├── Field missing → API change or bug?
│   │   ├── Check if field exists in verbose output → Compare field path against the pinned contract
│   │   └── If truly missing → Product bug
│   └── Value wrong → Product bug
└── All assertions correct but failing → Check test logic → Fix
```

> 六层排除链纪律（与 `test-result-analysis` skill 一致）：**环境 → 网络 → 证书 → 变量 → Content-Type → 断言**，逐层排除完才写"疑似产品缺陷"；不能稳定复现的失败只输出"证据不足"。误报会烧掉开发对自动化的信任。

**Reference**: See `references/diagnosis-guide.md` for detailed diagnosis patterns.

### Phase 5: Report Output

**Objective**: Generate final test report.

For executed suites, render both formats from the same result artifact. For plan-only tasks, record the planned scope and skip execution totals.

#### Markdown Report (inline in response)
```markdown
## Test Report: <Feature Name>
**Date**: YYYY-MM-DD HH:MM
**Environment**: <env> (<url>)
**API**: <endpoint>

### Summary
| Metric | Value |
|---|---|
| Total test cases | N |
| Passed | N (N%) |
| Failed | N (N%) |
| Warnings | N |

### Failed Cases Analysis
| Case | Expected | Actual | Root Cause | Type |
|---|---|---|---|---|
| ... | ... | ... | ... | Script Bug / Product Bug / ... |

### Bug Report (Product Bugs only)
| Bug ID | Severity | Description | Reproduction | Evidence |
|---|---|---|---|---|
| BUG-001 | P0 | ... | query=xxx | API response: ... |

### Key Findings
1. Finding 1
2. Finding 2
```

#### Excel Report (via --export flag)
Use `export_excel(artifact, path)` for the same artifact used for the Markdown report.

### Phase 6: Iteration (if applicable)

If user provides:
- Developer feedback (e.g., "开发说level=1/2/3代表省市县") → Check against the versioned contract, record the reason for any change, then rerun
- New test cases → Add to script → Re-run
- Environment change → Update config → Re-run

## Anti-Patterns (MUST NOT do)

| Anti-Pattern | Why | Instead |
|---|---|---|
| Probe an unclassified endpoint | Possible side effects | Start with the contract or fixture |
| Generate only markdown tables | Not executable | Generate Python script |
| Claim execution without evidence | Misleading result | State the scope actually run |
| Trust first run | Script bugs exist | Diagnose and fix |
| Only report pass/fail count | No actionable info | Include root cause analysis |
| Hardcode expected values | Fragile | Use configurable test data |
| Ignore None/empty responses | Script crashes | Use `or []`, `or {}`, `or ""` |
| 写操作无唯一业务键 | 重复运行产生重复数据，测试本身污染环境 | 写用例必须带幂等键（唯一业务键） |
| 无重置直接写 | 恢复不了就毁数据 | 恢复证据不完整 → SKIPPED-NO-RESET，禁止写 |
| 断言只看 HTTP 200 | "页面假成功"——业务码错了照样绿 | 状态码 + 业务码 + 关键字段联合断言 |
| 瞬时失败盲目重跑 | 把数据污染刷成"偶发" | 仅三条件齐备（瞬时/状态明确/可重复）才自动恢复 |

## Additional Resources

### Reference Files

- **`references/standard-request-params.md`** - MANDATORY complete parameter template for `/rcm/` endpoints (35 params, high-risk list)
- **`references/test-script-template.md`** - Contract assertions and reusable runner example
- **`references/diagnosis-guide.md`** - Detailed failure classification patterns and decision trees

### Related Skills

- **three-musketeers** - For structured multi-perspective analysis of test results
- **test-case-generator** - For generating test case design documents (analysis only, no execution)
- **xlsx** - For Excel report formatting when needed
