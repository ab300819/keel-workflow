# schema 漂移 诊断模式

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 职责

只读扫描所有 keel 产物的 `spec_version` frontmatter 字段，对照各 skill `references/realign.md` 顶部"当前 spec_version"常量，输出结构化报告。**不触发 realign**，不修改任何文件。

## 扫描范围

| 产物 | 来源 skill | spec_version 常量位置 |
|---|---|---|
| `docs/devdocs/01-requirements.md`（含拆分文件） | requirements | `skills/requirements/references/realign.md` |
| `docs/devdocs/02-system-design*.md` | system-design | `skills/system-design/references/realign.md` |
| `docs/devdocs/03-test-*.md`（含 `03-test-cases.md` 与 `03-test-unit.md` / `03-test-integration.md` / `03-test-e2e.md` 拆分文件） | verify | `skills/verify/references/realign.md` |
| `docs/devdocs/04-dev-tasks*.md` | system-design | `skills/system-design/references/realign.md` |
| `docs/devdocs/05-insights.md` | requirements | `skills/requirements/references/insights/realign.md` |
| `docs/devdocs/00-baseline.md` | retrofit | `skills/retrofit/references/realign.md` |
| `docs/devdocs/00-context.md` | onboard | `skills/onboard/references/realign.md` |
| `docs/devdocs/backlog.md` | backlog | `skills/backlog/references/realign.md` |

**台账（`tasks` / `backlog`）**：`tasks.v3` / `backlog.v3` 为当前；仍为 `tasks.v2` / `backlog.v2` → drift，建议动作固定为 由 pipeline 回扫（台账迁移 `.keel/bin/keel migrate`），⛔ 不建议直接回扫任务或手工改；迁移前所有写状态的 keel 命令都会拒绝执行。`backlog.md` 由工具生成，自带 `spec_version`。

⛔ **`00-baseline.md` 只做结构性 drift 检测**（缺失章节 / frontmatter 字段），
realign **不得改写**其带 `用户确认` / `已有文档` / `推导待确认` 标注的正文——
那些内容问人和挖证据才得来，重生成产不出来。详见
[retrofit/references/realign.md](../../retrofit/references/realign.md)。

**独立扫描（在主报告独立章节呈现，不并入 A/B 类产物主统计）**：
- `docs/codebase-insight.md` — 按其自有 `schema_version + commit_hash` 字段扫描（retrofit 只读盘点的独立机制；判据：`schema_version` 不匹配 skill 常量或自 `commit_hash` 以来扫描范围内的代码有变更（判法见 [retrofit 只读盘点](../../retrofit/references/codebase-insight.md#缓存机制)，⛔ 不直接比 HEAD）= 需要重扫，由 retrofit 只读盘点处理，**不**纳入 realign 编排）

**特殊检测：dev-workflow（无文档产物的证据链 drift）**：

dev-workflow 的产物是代码 + 证据链（AC 表、内审/外审记录、测试代码）而非 markdown 文档，**无 frontmatter 可扫**。其 spec drift 通过间接证据检测：

- 读取 `skills/dev-workflow/references/realign.md` 顶部当前 `spec_version`（如 `devflow.v1`）
- 取已完成任务（`.keel/bin/keel task list --status 已完成`，或读生成区），检查其在 `04-dev-tasks*.md` 的定义块是否含 `Realigned-From: <old_spec>` 尾注
- 若当前 `spec_version` 有效且任务无 `Realigned-From` 尾注 → 视为"可能需要 realign"（态：`drift`，详因由 dev-workflow 的 [realign Migration Matrix](../../dev-workflow/references/realign.md) 最终判定）
- 若当前 `spec_version` 是 `devflow.v1`（首版，无前置版本）→ 所有已完成任务视为 `current`（无历史可 drift）

报告时 dev-workflow 产物以任务粒度统计（例：`T-01 ~ T-12 中 3 个任务疑似 drift`），建议动作为 `/dev-workflow <task-id> --realign` 或 由 pipeline 回扫。

**判据精确性局限**：上述检测为启发式（基于尾注存在性），实际 drift 最终由 `dev-workflow --realign` 子流程的证据复核判定。schema 漂移 只做"建议性"标记，不作为阻断依据。

## 输出三态

| 状态 | 判据 | 示例 |
|---|---|---|
| **current** | `spec_version` 字段存在且等于当前常量 | `design.v1 == design.v1` → current |
| **drift** | `spec_version` 字段存在但落后 | `design.v1 < design.v2` → drift |
| **legacy** | 无 `spec_version` 字段 | 旧产物未迁移，建议 `/retrofit` 首次化 |

## 报告格式

```markdown
# Schema Drift Report

生成时间: 2026-04-23T10:30:00+08:00

## 总览

| 状态 | 产物数 |
|---|---|
| current | 5 |
| drift | 2 |
| legacy | 1 |

## 详情

### Drift 产物（需要 realign）

| 产物 | 当前 spec_version | 目标 spec_version | 建议动作 |
|---|---|---|---|
| docs/devdocs/02-system-design.md | design.v1 | design.v2 | 由 pipeline 回扫或请架构师回扫设计 |

### Legacy 产物（需要首次迁移）

| 产物 | 建议动作 |
|---|---|
| docs/devdocs/01-requirements-legacy.md | /retrofit |

### codebase-insight（独立）

| 状态 | commit_hash |
|---|---|
| schema_version=1 / commit_hash=abc1234（扫描范围内无变更） | current |
```

## 权重与阻塞性

- schema 漂移 作为**诊断模式**，不阻塞任何下游流程
- sync 的 health report 可选择性合并 drift 列（权重低，见 `skills/sync/`）
- 不与 文档对齐 / 实现验收 / UI对齐 的主流程判定耦合

## 实现约束

- ❌ 只读，不写任何文件
- ❌ 不触发 realign 或 retrofit（只报告）
- ❌ 不调用其他 skill 的 realign 子流程
- ✅ 输出可独立保存到 `docs/devdocs/schema-drift-report.md`（可选，由用户决定）
- ✅ yaml-summary-v1 信封：details 含 `{current_count, drift_count, legacy_count, drift_items, legacy_items}`
