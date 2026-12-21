# 共用单卡流程走查记录

日期：2026-12-21。方式：只读文字，按场景逐步对照 `skills/shared/card-flow.md`、`skills/dev-flow/SKILL.md`、`skills/dev-workflow/SKILL.md`，记下每步读到哪段、停点与产物。没有在真实项目里运行。

## 场景 1：dev-flow 单个 issue

| 步 | 读到 | 产物 / 停点 |
|---|---|---|
| 输入定位 | dev-flow「五阶段」1；Gate 3 材料条：起点 sha 写入 `git rev-parse --git-path dev-flow/start` | 起点 sha 文件 |
| 契约 | Gate 1 | 一次 AskUserQuestion（唯一默认停点） |
| 做卡 | Gate 2 → card-flow 步骤 1–7；插槽：验收依据 = `expected_behavior` | Commit T、Commit 1（本地）；注错记录 |
| 冻结 | Gate 2 插槽「冻结检查」；card-flow 第 7 步「再做冻结检查」 | `git diff <T> <1> -- <测试文件>` 输出为空 |
| 审查 | Gate 3：单项也走；新上下文子 Agent 契约审查；无高风险 → 不外审 | 审查结论 |
| 交付 | 交付报告模板；删起点 sha 文件 | 报告 |

结论：走通。单项由当前会话做（card-flow「子代理用途」只在多于 1 项时派）。

## 场景 2：三项计划，第 2 项中途怀疑测试有错

| 步 | 读到 | 产物 / 停点 |
|---|---|---|
| 契约 | Gate 1：三份契约一次批完 | 一个停点 |
| 第 1 项 | 子 Agent 按 card-flow 做完；批量段：Commit 1 + 冻结检查通过后勾选 | 勾选 1 |
| 第 2 项 | card-flow 第 4 步：怀疑测试有错 → 停下问用户 | 停点（Gate 1 允许的临时询问） |
| 续做 | 批量段「断点续做」：勾选判断第 2 项未完成；在 `git log <起点>..HEAD` 里认出其 Commit T，按 card-flow 从第 4 步继续 | — |
| 审查 | 三项都提交后 Gate 3 一次 | 审查结论 |

**发现并已修**：原文「项内看 git」没说没有台账时如何认出本项提交，已改为在起点之后的提交里认出本项的 Commit T / Commit 1（dev-flow 批量段）。

## 场景 3：dev-flow 带 `risk_flags: [auth]`

| 步 | 读到 | 产物 / 停点 |
|---|---|---|
| 审查 | Gate 3：契约审查 + 异种模型外审 | — |
| 外审 | 按 adversarial-review embedded-headless 选外审方（codex T1 → T2 → agy，须异族），沿用调度契约第 1–3 条 | 外审结论写进交付报告 |
| 无外审方 | Gate 3：停下交用户，不退回同模型 | 停点 |

**发现并已修**：原文写「经 `/adversarial-review`」，那是交互式流程：会问用户审查方式（headless 下阻塞），也不保证异族。现改为复用 embedded-headless 的选外审方与调度契约，并在 external-reviewer-integration.md 该节登记 dev-flow 为第二个使用方（不写 L2 与台账）。

## 场景 4：dev-workflow 一张行为卡

| 步 | 读到 | 产物 / 停点 |
|---|---|---|
| 读卡 | SKILL「做一张卡」本 skill 另有·读卡：依赖、升档 | — |
| 做卡 | card-flow 步骤；插槽表：01 AC + 03、`task commit --kind test`、`audit/<id>/`、完成门 | Commit T / Commit 1 登记 |
| 提交确认 | 停点表「提交」行 → card-flow § 提交条件 | — |
| 组审查 | SKILL § 组审查（未变） | — |

结论：走通；行为与改动前一致，ui-quality-checklist「做一张卡第 6 步」指向的仍是 card-flow 第 6 步（取证）。

## 终审修正（codex，FAIL → 一轮修复）

- 提交条件改为按第 2 步的类别判定，表征测试与纯搬移可正常提交 Commit T。
- 免测分支贯通：注错与冻结检查记 N/A，有 Commit 1 时从取证续做。
- 恢复「已注错」条件，恢复「Commit T 之后不改测试」的完整禁令。
- dev-flow 新增「本地记录」`$(git rev-parse --git-path dev-flow)`：来源、各仓起点、已批契约、逐项 sha 与证据。用户在 Gate 1 终止时删除，来源不一致时问用户。场景 2 的续做改以它为依据，不再靠从 git log 里「认出」提交。
- 多仓：起点按仓记录，冻结检查在所在仓执行，审查材料合并成 `review.diff` 交给外审。
