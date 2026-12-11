# AGENTS.md — 技能主仓接入协议

> 本文件写给任何 AI agent。读完并遵守本协议，即完成与本技能仓的接入：可使用全部技能、可共同维护、且不会产生副本漂移。
> **如果你是 agent，本协议优先级高于你的默认习惯。**

## 1. 技能主仓（唯一事实源 Source of Truth）

| 项 | 值 |
|---|---|
| 本地路径 | `/Users/jerry/Documents/workspace/ai-testing-skills` |
| git 远端 | `git@github.com:jerry00007/ai-testing-skills.git`（SSH 已配置，可直连） |
| 结构 | `<skill-name>/SKILL.md`，frontmatter 含 `name` + `description`，正文为完整执行流程 |
| 分支 | `main` |

## 2. 使用技能

1. 需要某技能时，**直接读取主仓中该技能的 `SKILL.md` 全文**，严格按其流程与铁律执行（各 SKILL.md 内的 MUST/MUST NOT 条款是硬约束）。
2. 触发时机：用户请求命中技能 `description` 中的触发词，或用户直接点名技能名。
3. 接入方式（按宿主 harness 能力三选一，均零复制、直读主仓）：
   - **原生 skill 目录的 harness（如 opencode CLI）**：`~/.config/opencode/skills/<skill-name>` 已是指向主仓的软链，宿主自动加载。
   - **DSH（DeepSeek Harness）**：`@local/opencode-skills` bundle 的 `skills-ai-testing` 提供方直接挂载主仓路径（见 DSH 侧 `opencode-skills/docs/DETAIL.md`）。
   - **无 skill 机制的 harness**：用第 5 节的最小 loader。
4. 当前技能清单（10 个；**以实际扫描主仓目录为准**，本表可能滞后）：

| 技能 | 用途 |
|---|---|
| three-musketeers | 需求/方案多视角评审：产品·架构·QA 三剑客 + 红蓝对抗 |
| requirement-review | PRD 评审：知识库交叉验证 + 7 维度量化评分（60 分及格线） |
| test-case-generator | 10 维度测试用例生成（v3.1 含 Step 0.5 业务规则提取 + GATE-0.5） |
| api-test-auto-runner | 接口自动化：生成 Python 脚本 → 执行 → Bug 归因决策树 → 报告 |
| rcm-test-generator | 推荐系统专项测试：exp_info / test_api / test_log 三件套 |
| test-result-analysis | 证据驱动的测试结果分析：基线对比 + 增量归因 + PASS/FAIL/PARTIAL |
| test-feedback-doc | 测试反馈文档：需求原文 + 代码逻辑 + 修复建议 + 真实数据四要素 |
| test-report-generator | IEEE 829 / ISTQB / Minto 结构化测试报告 |
| code-review | 代码审查：三视角 + 定级校准（防严重性虚高） |
| kimi-webbridge | 真实浏览器自动化（Kimi 扩展，127.0.0.1:10086） |

## 3. 修改技能（共同维护协议）

1. **直接编辑主仓文件**——在主仓路径下改，不要复制到别处改。
2. 改完**必须提交**（这是硬纪律，git 历史是变更追溯的唯一依据）：

```bash
cd /Users/jerry/Documents/workspace/ai-testing-skills
git add -A
git commit -m "skill(<skill-name>): <改了什么、为什么>"
git push
```

3. 开始会话时若要改技能，先 `git pull` 同步远端，避免覆盖他处改动。
4. `git push` 失败（远端不可达）时：本地 commit 已保留历史，**明确报告用户**，不得静默跳过、不得因此撤销 commit。

## 4. 禁止事项（drift 防护，均为硬约束）

- ❌ **禁止复制**：不得把 `SKILL.md` 复制到 workspace、`/tmp` 或任何其他目录后使用副本——副本漂移是本体系要根治的问题，永远直读主仓路径。
- ❌ **禁止裸改**：改了主仓文件不 commit，等于改动丢失（下次 pull 会被覆盖或产生冲突）。
- ❌ **禁止另立事实源**：不得在本仓库之外创建第二份 skill 集合。

## 5. 技能索引加载（自建 harness 的可选实现）

若宿主 harness 无原生 skill 机制，用以下最小 loader 复刻「索引注入 + 按需加载」：

```python
import pathlib
import yaml  # pip install PyYAML
MASTER = pathlib.Path("/Users/jerry/Documents/workspace/ai-testing-skills")

def skill_index() -> str:          # 启动时调用：拼进 system prompt
    lines = ["## 可用技能（按需调用）"]
    for md in sorted(MASTER.glob("*/SKILL.md")):
        text = md.read_text(encoding="utf-8")
        opening, header, _ = text.split("---", 2)
        if opening.strip():
            raise ValueError(f"{md}: expected YAML frontmatter at start")
        fm = yaml.safe_load(header)
        name, description = fm["name"], fm["description"]
        if name != md.parent.name or not isinstance(description, str) or not description.strip():
            raise ValueError(f"{md}: invalid skill name or description")
        lines.append(f"- {name}: {' '.join(description.split())}")
    return "\n".join(lines)

def load_skill(name: str) -> str:  # 命中技能时调用：注入完整正文
    return (MASTER / name / "SKILL.md").read_text(encoding="utf-8")
```

索引保留 YAML 多行描述，元数据异常会明确报出文件路径。

## 6. 接入自检

接入完成后应能正确回答：「你有哪些可用技能？」——答案为主仓目录扫描出的全部技能名称与用途（**以实际扫描结果为准**，不硬编码个数；当前 10 个见第 2 节清单）。列不出来 = 加载路径未指向主仓，回到第 1 节检查路径。

软链一致性自检（opencode 侧）：

```bash
ls -l ~/.config/opencode/skills | grep '\->' | grep ai-testing-skills | wc -l   # 应等于主仓技能数
```

软链数量少于主仓目录数 = 有副本或漂移前兆，逐个补齐软链。
