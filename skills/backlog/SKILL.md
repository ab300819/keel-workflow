---
name: backlog
description: 管理 keel 中暂缓但需追踪的事项：登记、查询、重新激活或关闭。不用于 Jira/Linear 或 Sprint 容量管理。
allowed-tools: Read, Write, Glob, Grep, AskUserQuestion, Bash
metadata:
  patterns: [registry, workflow-bridge]
  interaction: command-driven
  handoff: yaml-summary-v1
user-invocable: true
writes_backlog: backlog.v4
---

# Backlog 暂缓任务池

- 共享约束 SSOT：[../shared/constraints.md](../shared/constraints.md)

> 本 skill 遵循共享约束 SSOT：门控标记、yaml-summary-v1、Task 委托、用户确认、Recovery 格式、只读 / dry-run、FUTURE 标注、realign / spec_version 见 [skills/shared/constraints.md](../shared/constraints.md)。本文件只描述 backlog 私有规则。

## 定位

`backlog` 是 keel 的**暂缓任务池**：记录暂时不进入当前开发闭环、但未来需要追溯的事。

每条是一份项目级记录 `docs/devdocs/records/backlog/BL-<日期>-<短名>.json`，不随需求收尾删除，在哪个分支上都能登记，来源需求分支由工具填。状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义) 处理，无权时交回派你的会话。每条的长说明写在可编辑的 `docs/devdocs/backlog/<编号>.md`。

边界：

- 区分于 PO grooming：不做产品排序、价值评审、负责人分配。
- 区分于 Jira / Linear：不维护看板、泳道、Sprint 容量。
- 区分于 `04-dev-tasks.md`：不表示当前已排期任务，只表示暂缓且可追溯。

## 入口与触发词

### CLI 入口

每个动作对应一条 keel 命令（垫片缺失、退出码与被拦处理见 [§ keel 工具](../shared/constraints.md#keel-工具)）：

| 动作 | 命令 |
|---|---|
| 入池 | `.keel/bin/keel backlog park --slug <短名> --note "<一句话>" --by <来源 skill> [--origin "<外部建议的出处>"] [--related <编号,…>]`，输出编号 |
| 改摘要 | `.keel/bin/keel backlog note <编号> --note "<一句话>"` |
| 重新激活 | `.keel/bin/keel backlog reactivate <编号> --target-flow <skill> --target-id <去向>` |
| 关闭 | `.keel/bin/keel backlog close <编号> --reason "<原因>"` |
| 取代 | `.keel/bin/keel backlog supersede <编号> --by-id <BUG / ADR / BL 编号>`（可选终态） |
| 列出（可按状态） | `.keel/bin/keel backlog list [--status <status>]`；单条用 `backlog get <编号>` |

- 需要长说明时：先 park 拿编号，再 `.keel/bin/keel doc new backlog-detail --id <编号>` 建详情文件，写「背景」和「重新激活条件」。状态与摘要只在记录里，不写进详情。

### 编排入口

pipeline 的 backlog 场景路由到本 skill，传入：

```yaml
skill: backlog
mode: read | dry-run | apply
inputs:
  command: park | note | reactivate | close | supersede | list
  id: BL-<日期>-<短名>   # park 时不传，改传 slug、note
expected_output: yaml-summary-v1
```

### 触发词

明确管理暂缓项时触发：`暂缓`、`任务暂缓`、`先记下`、`暂时不做`、`回到 backlog`、`backlog 管理`、`backlog entry`、`park`、`reactivate`。

触发词冲突处理：

| 用户意图 | 路由 |
|---|---|
| “这个 P3 先记下 / 暂时不做 / 放 backlog” | `backlog` |
| “列出 backlog / 重新激活导出功能那条暂缓项” | `backlog` |

## 条目字段

字段与取值见 `.keel/bin/keel schema backlog`，由工具校验，被拦时按提示处理。

工具不判定的语义：

- 摘要用一句话说清是什么事；只在当前需求里有意义的编号（F / REQ / AC / T 等）收尾后就不存在，工具不收，要点直接写成文字。
- `target_id` 按去向填：变成需求的写接手的需求分支名，变成决策或缺陷的写 ADR、BUG 编号，变成经验的写 `patterns/<短名>.md`。`closed` 的 `reason` 写不再处理的原因。

## 状态机

状态迁移由命令保证（只能从 `parked` 迁出）。

- `reactivated` 表示已消费到目标流程，不等于 done。
- 没有 `done` 状态；完成度由目标流程自身记录。

## 生产侧衔接

入池按 [CLI 入口](#cli-入口) 的 park 命令处理。

适合入池的场景（由用户或编排层判断后调用）：

| 来源 skill | 入池场景 |
|---|---|
| `system-design`（拆任务） | 任务暂缓、依赖未就绪、超出当前迭代但需追踪 |
| `verify` | P3 问题可入池（⛔ 目前不自动）；P1/P2 不应直接 parked，需按 verify 路由处理 |
| `requirements` | 探索或拆分中搁置的目标 / 需求条目，暂不进入当前范围；[外部建议](../requirements/references/external-insights.md#去向)里确认要做但暂缓的，以及拒绝但原因值得留下的 |
| `dev-workflow` | **里程碑段内 / 段末**冒出的新想法：用户自然语言说出，按 [新想法承接](../dev-workflow/references/task-orchestration.md#新想法承接不污染主线上下文) 入池 |

## 消费侧转化路径

重新激活时按条目内容选目标流程：

| 条目内容 | target_flow |
|---|---|
| 新需求，或已有需求的补充 | `requirements` |
| 缺陷 | `bugfix` |
| 已足够明确、可直接排期 | `system-design`（拆任务） |
| 决策 | `system-design`（设计） |
| 经验 | `sync`（沉淀经验） |

调度的会话先带着 BL 编号走目标流程，去向写好后，再由有权会话执行重新激活。去向是需求时，接手的目标（F）在 `origin` 里写上这条 BL 的编号，挂到已有目标的补进它的 `origin`；`--target-id` 填该需求分支名，工具不核对分支在不在，照 `docs/devdocs/state/meta.json` 的 `branch` 抄。

若目标分支或编号还没有，保持 `parked` 并返回 `partial`，提示先运行目标 skill。

## 追溯能力

- `related_ids` 记录相关的 BUG / ADR / BL。
- 状态迁移历史看 `docs/devdocs/records/backlog/` 的 git 历史。

## 不做什么

- 不维护负责人、优先级看板、泳道、Sprint 容量。
- 不替代 Jira / Linear / GitHub Issues。
- 不自动改 `pipeline` / `system-design` / `verify` / `requirements`，仅声明后续集成契约。

## Realign

结构演进见 [references/realign.md](references/realign.md)。

## 子 Agent 摘要格式

**yaml-summary-v1 envelope**：见 [skills/shared/constraints.md § 2](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot)

**summary.details 私有字段**：

| 字段 | 值域 / 示例 |
|---|---|
| `mode` | `park` / `note` / `reactivate` / `close` / `supersede` / `list` / `realign` |
| `entries_added` / `entries_updated` | 本次新增或更新条目数 |
| `status_counts` | `{parked: 3, reactivated: 1, closed: 2, superseded: 0}` |
| `affected_entries` | `["BL-<日期>-<短名>"]` |
| `target_flow` / `target_id` | reactivated 时写入目标 |

**产物字段**：`output_files` 列出本次写的记录与详情文件；`new_ids.backlog_entries` 记录 `BL` 编号。
