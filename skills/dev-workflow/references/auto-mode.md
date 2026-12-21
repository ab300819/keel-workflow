# 无人值守模式

无人值守（协议参数 `unattended`，用户须明说）沿用 [SKILL.md § 一次调用](../SKILL.md#一次调用) 的同一套流程，区别只在：各确认点按下表自动处理，不可恢复的问题立即停下并输出续做命令。⛔ 不推送远程。

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `max_retries` | 3 | 单卡内测试失败、Blocker 修复各自的重试上限 |
| `fix_suggestions` | false | 尝试修复 Suggestion（默认跳过） |

## 前置条件

| 条件 | 检测方式 | 失败处理 |
|------|----------|----------|
| 工作区洁净或续做 | **每个代码根**的 `git status --porcelain` 均为空，**或**变更属于执行队列首张卡（续做豁免）；未提交的 `docs/devdocs/state/` 改动见 [task-orchestration.md § 原子提交规则](task-orchestration.md#原子提交规则) | 不属于首张卡的脏工作区 → fail-fast |
| 依赖状态 | 无「进行中」的前置依赖 | fail-fast，报告阻塞链 |
| 任务文档存在 | `04-dev-tasks*.md` 可读 | fail-fast |
| 编号完整 | 按 [system-design 拆任务](../../system-design/references/task-breakdown.md#追溯与设计稿) 校验需求关联，按 [义务按档计算](../../shared/constraints.md#义务按档计算) 校验应有的测试编号 | fail-fast |

> **「每个代码根」怎么遍历**：路径取自握手 `workspace_context.code_roots`（[shared/constraints.md](../../shared/constraints.md) §3 `task/workspace-context`）。`mode` 为 `inline` 时它是单项、就是仓库根。
>
> `mode` 不是 `inline` 时还须额外检查本仓（文档仓）自身，并排除代码根对应的条目（判据见 [workspace-topology/references/protocol.md §7](../../workspace-topology/references/protocol.md#7-工作区洁净检查gitlink-排除)）。⛔ 只查本仓是无人值守下最危险的失败：文档仓干净、代码根一堆未提交改动时会被判成「洁净」。
>
> **续做豁免**：fail-fast 后工作区可能残留失败卡的未提交改动；改动文件与执行队列首张卡的「涉及文件」匹配即放行到断点判定。

## 确认点的处理

| 确认点 | 无人值守下 |
|--------|-------------------|
| 提交 | Commit T 新测试按预期失败且无基线外新失败、Commit 1 测试全过且无 Blocker 时自动提交 |
| Suggestion | 跳过（`fix_suggestions` 时尝试单次修复，不重试），写进交付报告 |
| 不相关改动 / 进行中依赖 | fail-fast（报告文件列表 / 阻塞链） |
| 测试失败、Blocker 修复 | 单卡内各重试 ≤ `max_retries` 次，每次先分析失败原因再修；耗尽 fail-fast，⛔ 不降级为跳过 |
| 怀疑测试本身有错 | fail-fast（⛔ 不改测试） |
| 自动补充依赖 | 静默记录 |
| 后置全量测试失败 | 记入交付报告标 ⚠️（卡已提交，不回滚、不 fail-fast） |
| 组审查 | 照常发起；首轮 Blocker 开修复卡修完复审；第二轮仍有 Blocker、外审 `EXT_BLOCKED`、外审调用失败或交回不合 L2 且重跑或换外审方仍不成 → fail-fast，组内卡保持 `review_pending` |
| 里程碑段末 | ⛔ 不等人、⛔ 不自行放行：见下节 |
| 缺失内容 | ⛔ 不猜测补齐，fail 并记录 |

fail-fast 时：已提交的卡保留，写检查点，输出 `resume_command`（不带 `M-XXX`）。

## 里程碑段末

段末停点要求人实际使用一遍，无人值守下无人可用——这不是失败，是「做完了可执行的部分，剩下需要人」。按 [constraints.md](../../shared/constraints.md) `confirm/headless-fail-safe` 返回 `partial`（⛔ 不伪造 `failed`，也 ⛔ 不整体报 `success`），并满足 `confirm/headless-report` 四项：

```yaml
status: partial
summary:
  headline: "M-001 实现完成，等待人工验证；M-002 未开始"
  details:
    current_milestone: M-001
    milestones_pending: [M-001]
    milestone_goal: "用户能注册登录，并看到自己的清单"
    verification_prompt: "请实际走一遍：<入口 / 命令>，然后回答能用还是有问题"
blockers:
  - "M-001 需要人工使用验证后才能进入 M-002（默认阻断）"
next_recommended:
  skill: dev-workflow
  args: "T-06~T-09"        # 下一段的续做命令，⛔ 不用 M-XXX
```

⛔ 这些事实必须随摘要传递，不能只落在检查点文件里——pipeline 只消费信封。段末检出问题时同理：输出判断与理由，保留默认阻断，返回 `partial`，⛔ 不把自己的意见当成用户批准。

## 交付报告

批量结束或 fail-fast 时输出，字段随 [SKILL.md § 子 Agent 摘要格式](../SKILL.md#子-agent-摘要格式)，另加：

| 字段 | 含义 |
|------|------|
| `tasks_pending` | 未完成的卡与原因（中断 / Blocker / 重试耗尽） |
| `suggestions_skipped` | 跳过的 Suggestion |
| `resume_command` | 续做命令（可复制执行） |

检查点格式见 [task-orchestration.md § 检查点文件](task-orchestration.md#检查点文件)。
