# dev-workflow 精简走查记录

> 对应设计稿 [2026-12-21-dev-workflow-lean-design.md](2026-12-21-dev-workflow-lean-design.md) §8 与实施计划 Review Focus。分支 `refactor/dev-flow-opt`。
> 工具部分为实跑（临时 git 仓 + 本分支 keel.py）；规格部分为按文件逐步推演，未在真实项目里跑。

## 1. 机器检查

| 检查 | 结果 |
|---|---|
| `bash scripts/check-python.sh` | ruff、mypy --strict 通过；自测 204 个用例全过；health-lint selftest 13 条全命中 |
| `bash skills/shared/scripts/checks/test-checks.sh` | 13 个用例全部通过 |
| `health-lint --skills-dir skills` | blocker=0 warning=1（唯一一条是迁移夹具里的 `review_state`，本次之前就有）；main 上同命令 warning=26（dev-workflow size-cap 与旧名引用），本分支全部消除 |
| dev-workflow SKILL.md 正文 | 15.6KB（原 33.7KB，上限 24KB） |
| `git diff --check main...HEAD` | 干净 |
| `rg -w 'Test Agent\|Impl Agent\|INT_REVIEWED\|INT_UNRESOLVED\|int_review_state' skills` | 只剩 `skills/dev-flow/SKILL.md`（本轮不改） |
| 链接锚点（临时脚本按 GitHub 规则算标题锚点） | 本次改动涉及的文件零断链；剩余 10 条在 requirements、sync 的示例链接里，本次之前就有 |

## 2. 工具走查（实跑）

临时仓里建三张卡：T-1（F-001，audit）、T-2（F-001，依赖 T-1）、T-3（无 F）。

| 步骤 | 结果 |
|---|---|
| `task add` 不传 `--batch` | T-3 的 `batch` = `T-3` |
| T-1 只登记代码提交就设 `review_pending` | 拒绝，报错给出两条出路：补 Commit T 并 `--kind test` 登记，或 `--test-exempt-reason` |
| T-2 先 Commit T、中间夹一个别组提交、再 Commit 1，登记 + `--record` | 通过；建卡时已写 `batch`，设 `review_pending` 不必再传 |
| T-3 登记免测理由 | 通过 |
| `task diff F-001` | 只含 T-1 代码、T-2 测试与代码三个提交；夹在中间的别组提交不在材料里 |

（Review Focus 1、2）

## 3. 规格走查（推演）

### 3.1 单卡行为卡（主会话）

读 SKILL.md → 做一张卡 1~7 步在当前会话完成，不派子代理；第 3 步 Commit T，第 5 步注错在绿之后；登记命令照抄可执行（已在 §2 实跑同形命令）；完成门在 `task set --status review_pending` 时检查。一次调用收尾：受影响测试 → `/sync` → 自描述 → Commit 2。所在组还有卡未提交时不审，摘要 `groups` 字段写「还差 N 张未提交，组齐后审」（Review Focus 3）。

### 3.2 批量 3 张卡、2 个组（F-001：T-1 audit 首卡 + T-2 依赖 T-1；F-002：T-3）

- 每卡 1 个子代理做整卡，交回 sha、测试结果、注错记录；驱动会话登记。
- T-1 提交后停在 `review_pending`（F-001 组还有 T-2 未提交，不审）。
- **走查发现的缺陷**：原文「依赖未完成停下」会让 T-2 等 T-1 转 `已完成`，而 T-1 要等组齐（含 T-2）才审——互相卡死。已修（877cf06）：依赖为 `review_pending` 时下游照常开工，task-orchestration 错误处理表加一行。
- T-2 提交后 F-001 组齐 → 立即审：材料 `task diff F-001` 含 T-1、T-2 全部 Commit T 与 Commit 1；组内有 audit → verify + 异种外审。T-3 提交后 F-002 组单独审。没有逐卡审查。

### 3.3 外审选择

- 宿主 Codex（GPT 族）：codex 同族跳过 → agy 选非 GPT 族模型，材料文件经 `--add-dir` 放行（agy 命令行不能跑 git，所以材料必须是文件）。
- 宿主 Claude：codex 可用即选 codex（T1 → T2）。
- 都不可用或都同族 → `EXT_BLOCKED`，组内卡保持 `review_pending`，停下交用户；无人值守 fail-fast（Review Focus 5）。

### 3.4 verify（清审）入口

verify 按 `batch` 分组，每组走 dev-workflow 组审查；同一组已审过不重复外审。旧项目升级后 `batch` 仍是旧批次号（含 `migrated-v3`）的卡，按 dev-workflow realign v6→v7 条目先改写再审（Review Focus 4）。

## 4. 未验证

- 真实项目单卡、批量各跑一次（需用户安排）。
- agy 作为 embedded-headless 外审方实际读到材料文件并返回可解析结论：本次未实跑；agy 命令行读文件的能力以 2026-11 的实测为依据。
- 外审 brief「先看全局再看细节」能否让外审方真的给出结构性意见，只能在真实组审查里观察。
