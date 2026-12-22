# 一致性检查

## 文档对齐

默认检查三层，可单查指定层。逐层分批，核对矩阵覆盖全部输入编号且数量一致。

### 层 1：原始需求 → 需求文档

**前提**：需求文档中应包含 `## 0. 原始需求` 章节。

| 文档类型 | `## 0. 原始需求` 状态 | 层 1 行为 |
|----------|----------------------|-----------|
| 新建文档 | 必须存在 | 正常执行语义对齐检查 |
| 历史/Retrofit 文档 | 可能不存在 | 输出 `⏭️ 前置缺失`，跳过层 1 |

**检测类型**：遗漏（原始需求未被 F/REQ/AC 体现）、过度扩展（超出原始需求范围）、偏移（语义偏离）。

### 层 2：需求文档 → 系统设计

按 [义务按档计算](../../shared/constraints.md#义务按档计算) 检查 F → 设计模块映射、行为型 AC → 实现路径、设计孤立项。

从 02 正文重新计算，不以生产方的原则校验、边界自查或审查表作为通过依据。

| 检查 | 怎么算 | 命中 |
|------|--------|------|
| 接口引用可解析 | §4 模块表「对外接口引用」「依赖接口引用」列的每个 `I*(§5.x)` → §5 中确有该接口 | **P1** |
| 接口有归属 | §5 每个接口 → 至少被一个模块的「对外接口引用」声明 | P2 |
| 数据模型有消费者 | §8 每个实体 → 在 §4 / §5 / §9 中被提及 | P3 |
| 不适用须有场景 | 02「设计审查」节的原则校验表中，标 `—`（不适用）的条目缺一句话场景说明（规则出处 [solid-principles-guide.md](../../system-design/references/solid-principles-guide.md)：「场景说不出来自然写不下去」）| P2 |
| §0 摘要存在 | 文档有 `## 0. 摘要` 且五项非空（`design.v2` 起必填）| P2 |
| §0 与正文不矛盾 | 「最可能后悔的地方」写"无"，但全文存在 `⏳` 未决项 | P2 |

**设计文档内部一致性**（ADR ↔ 正文同期修订）：委托 health-lint `design/adr-only-revision` 同款算法（详见 [pipeline/references/health-lint-implementation.md](../../pipeline/references/health-lint-implementation.md#designadr-only-revision)）。

| 维度 | 说明 |
|------|------|
| 触发条件 | 默认启用，git 不可用则跳过并在 verify-report 标 `health/git-unavailable`|
| 时间窗 | 默认最近 30 天 commit；与健康检查共享窗口配置 |
| 输出字段 | 复用 health-lint Finding schema（rule_id / severity / commit / adr_ids / declared_impact / hint）|
| 严重度 | warning（不阻断文档对齐，如需阻断走健康检查评分）|
| 写入位置 | verify-report.md 的"层 2"小节，独立子标题"设计文档内部一致性"|
| **去重规则** | verify-report 与 `.health-report.md` 用 `(rule_id, source_git_commit, ref_commit_sha)` 三元组互斥消费；若同 commit 在 `.health-report.md` 中 manual_decision 已 answered → verify 不重复报，仅标"已在 health-report 处理"|

### 层 3：需求文档 → 测试用例

检查行为型 AC → 测试用例映射、正向路径覆盖、异常路径覆盖。**复用 sync 默认流程内置检查的孤立编号检测能力**（只读模式，不修改文档）。

原始需求遗漏交 requirements 增补，偏移请用户裁定。设计缺口交 system-design，测试缺口回用例设计。`summary.details.docs` 返回 `layer1/layer2/layer3: pass | fail | skipped`。

## 开发就绪

拆任务后、开发前一次查全，明确指定任务时可限范围。核对所有范围内任务和 AC 均有结果。

**台账版本**：`04-dev-tasks.md` 为 `tasks.v3` 时，状态、依赖读生成区或 `.keel/bin/keel task list`；仍为 `tasks.v2` → 报 P1「台账未迁移」，交 pipeline 回扫（`.keel/bin/keel migrate`），D3/D5 不继续。

### D1：AC ↔ 测试用例对齐

检查每条行为型 AC（档为空）是否有对应的测试用例设计，带档 AC 与存量 CON 不在此统计（按 § [义务按档计算](../../shared/constraints.md#义务按档计算)）：

1. 读取 01（含分册）中所有行为型 AC 和带档 AC 显式引用的测试编号
2. 有上述检查对象时读取 `03-test-cases*.md` 中的追溯矩阵
3. 逐条检查 AC → UT/IT/E2E 映射
4. 输出未覆盖的行为型 AC 列表；带档 AC 若引用了测试编号，该测试按普通用例核对

### D2：任务文件路径具体性

检查 `04-dev-tasks*.md` 中每个任务的文件路径是否具体可执行：

| 检查项 | 合格标准 | 不合格示例 |
|--------|---------|-----------|
| 文件路径 | 明确到文件名 | "修改相关文件" |
| 方法/接口 | 明确到方法名或接口名 | "调整接口" |
| 测试方法 | 指定测试类型和编号 | "编写测试" |

### D3：任务依赖无环

检查任务依赖关系是否存在循环：

1. 读所有任务依赖关系：`.keel/bin/keel task list --fields id,depends_on`（依赖指向不存在的编号或自身，写入时已被工具拒绝，本维度只查环）
2. 构建有向图，执行拓扑排序
3. 若存在环路 → 报告环路路径

### D4：设计 ↔ 任务一致性

按 [义务按档计算](../../shared/constraints.md#义务按档计算) 对承担设计义务的任务检查第 1、2 项，所有任务均检查第 3 项。

1. 任务引用的模块/接口在 `02-system-design*.md` 中存在
2. 任务的文件路径与设计文档的**模块落位原则 / 模块-接口映射**一致（§7 代码落位原则，非完整目录树）
3. 无孤立任务（任务既未关联 F-XXX/AC-XXX，也未关联 CON-XXX）

### D5：里程碑分段可交付（仅划了里程碑时）

`01-requirements.md` §2 存在非 `—` 的「归属里程碑」值时检查：

1. 经 F 把任务映射到 M（任务卡不写 M，从 §2 归属列推导）
2. **跨 M 反向依赖**：M1 的任务依赖 M2 的任务（M2 排在 M1 之后）→ 报告
3. 每个 M 的目标句存在且描述一条使用过程，⛔ 不是「完成 F-001、F-002」这类目标罗列

⛔ **D3 无环 ≠ 可按 M 顺序交付。** 依赖合法不代表分段合法——反向依赖会让 M1 的闭包提前执行 M2 的任务，极端情况 M2 队列为空、它的验收门直接消失。

⛔ **不自动重划**。里程碑是人按需求规模定的产品切片，检出即报告，由用户调整划分或合并两段。

未划里程碑（整列 `—` 或无该列）→ 本维度跳过且不扣分；报告只写跳过原因（如「未划里程碑」）。

严重度按 [p-severity-rubric](p-severity-rubric.md)。修复去向：行为型 AC 无测试回用例设计，依赖环交架构师拆任务，路径不具体交架构师细化，D5 按上文由用户调整划分。`summary.details.readiness` 列 `ac_test_coverage`、`path_specificity`、`dependency_cycle`、`design_task_consistency`，划里程碑时加 `milestone_deliverable`。

## schema 漂移

按[版本扫描规则](schema-drift.md)分产物列状态与建议，独立统计代码洞察及开发证据。只诊断，不改写、不发起回扫、不阻断。
