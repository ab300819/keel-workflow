# 开发回扫

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 当前 spec_version

**`devflow.v8`**（审查组、用例与卡的对应由工具推出，轻量入口一次写全）

dev-workflow 没有自己的 md 产物，不在 drift 报告范围，按本文处理。

## 旧版升到 v8

卡、用例从 md 变成记录，不由回扫补：停下，告诉用户项目要先迁移，经同意后执行 `keel migrate`。迁移完成后，已完成的卡没有差距，未完成的卡按正常流程做。

## 与续做的关系

| 维度 | 续做 | 回扫 |
|---|---|---|
| 对象 | 没做完的卡 | 已完成、但证据不符合现行规范的卡 |
| 触发 | 任务被中断 | 编排层在握手 `task` 写「回扫开发」并限定范围：单卡、目标，或全部已完成任务 |
| 入口 | [task-orchestration.md § 3](task-orchestration.md#3-断点续做) | 本文 |

规范版本落后 ⛔ 不作为续做的判据。

## 步骤

1. 工作区不洁净就停下，给出续做命令。
2. 只取状态为 `已完成` 的卡，逐卡核对：引用的行为型 AC 有测试且能通过；用例填了 `impl`；档位要求外审的有外审记录。
3. 按卡列出差距，用户确认后才补。
4. 补齐：缺测试只加测试，不改实现；缺 `impl` 用 `set TC-N` 补；缺外审按[组审查](verification-flow.md#组审查)补做，新结论与旧记录并存。
5. 每张卡一个提交，信息按 [commit/style](../../shared/constraints.md#提交信息)。补了什么写进 `docs/devdocs/audit/<卡号>/`，卡的状态不变。
6. 再核对一遍，没有新差距就结束。

⛔ 不覆盖原有证据，不改既有断言，不改 git 历史；无人值守时不自行触发。没有登记提交的已完成卡归 retrofit。

返回 yaml-summary-v1，`details` 为 `{tasks_realigned, commits, skipped_tasks}`。
