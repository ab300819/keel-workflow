---
name: sync
description: 核对 keel 记录、追溯关系与代码是否一致，补齐能从测试结果得出的信息，生成进度报告；周期收尾时提取可复用的经验和模式。实施正确性审查用 verify。
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion
metadata:
  patterns: [reviewer]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 文档同步

保持 keel 文档与实际实现进度一致，检测偏差并更新状态。

## 快速开始

**一句话**: 同步文档与实现进度，检测 doc-code 偏差。

**最常见用法**: `/sync`（默认 trace+audit+check）

**不适合?** 验证对齐→`/verify`

接受中英文提问，中文回复，文档用中文。

## 触发条件

- 用户完成一个或多个开发任务后
- 用户要求检查文档与代码一致性
- 用户需要更新文档进度
- 定期同步（如 Sprint 结束时）
- 一轮开发结束后要沉淀经验、提取模式或总结踩过的坑（[沉淀经验](references/compound.md)）

## 运行模式

```bash
/sync                    → 默认：trace + audit + check，可带任务范围如 T-1 T-2
```

**沉淀经验**：用户说「沉淀经验」「提取模式」，或 pipeline close、dev-workflow 批末委托时，按[沉淀经验](references/compound.md)执行，只写 `docs/devdocs/patterns/`。

## 核心理念

### 追溯范围从哪算起

覆盖率与健康度必须标注 `coverage_scope`，取值和判法见[接管提交](../shared/devdocs-layout.md#编号与项目状态)。

### 同步时机

| 时机 | 同步内容 |
|------|----------|
| 任务完成后 | 按最新测试报告补用例的实现位置；任务状态落后列入偏差报告 |
| Sprint 结束 | 全量检查、进度报告 |
| 需求变更后 | 核对追溯缺口；需求修订交 `/requirements` |
| 代码审查后 | 设计决策变更列入偏差报告，交 `/system-design` |

## 工作流程

```text
1. 读取记录与文档（keel list / trace，02、测试报告）
   │
   ▼
2. 扫描代码库（工作区状态）
   ├── 检查文件是否存在（Glob）
   ├── 读测试结果（只采用能对应到本项测试的条目；没有对应结果时报告「未核实」，状态不改，不自己跑）
   ├── 检查未提交变更（git status）
   └── 参考提交记录（git log，辅助）
   │
   ▼
3. 对比分析
   ├── 任务完成状态
   ├── 测试覆盖情况
   └── 功能实现状态
   │
   ▼
4. 给出偏差报告：对话或摘要里的清单，不是文件
   │
   ▼
5. 按「进度报告」一节决定写不写文件
```

**测试结果**：握手 `inputs` 带来刚跑过的命令、提交和结果时用它，没有才读 `05-test-report.md`。命令跑到了那个测试、整次全部通过，就算它通过。

**重要**：检查基于**当前工作区状态**，而非仅依赖 git 提交历史。

## 模式详解

### 默认模式（trace → audit → check 自动串行）

无参数调用时自动执行三段流程：

1. **trace 阶段**：跑 `keel trace` 列出缺口，核对卡上登记的提交还能不能解析。详见 [trace-mode.md](references/trace-mode.md)
2. **audit 阶段**：在缺口之上核对带档 AC 的证据和待确认问题，并算健康度。详见 [audit-mode.md](references/audit-mode.md)
3. **check 阶段**：输出偏差报告与 health report；schema drift 取自 `health-lint --report drift` 的 `drift_score`，没取得时按 [health-scoring](references/health-scoring.md) 不计该项。

> audit/check 依赖 trace 的扫描结果，因此自动串行执行，不再作为独立子命令。

### 默认吸收规则

用例的实现位置能从测试报告确认的，直接补进记录；其余列入偏差报告。详见 [absorb-mode.md](references/absorb-mode.md)

## 同步命令

### 完整同步（默认）

```bash
/sync
# 流程: trace 核对 → audit/check → 补用例实现位置 → 用户确认 → 写进度报告
```

## 输出文件

### 进度报告

用 `.keel/bin/keel doc new progress-report` 建 `docs/devdocs/00-progress-report.md`，填健康度、偏差汇总和下一步；已有这份文件时改正文和 `generated_at`，再跑 `.keel/bin/keel render` 更新台账数据。任务与追溯的数字在工具生成区里，正文不复制。写完跑 `.keel/bin/keel doc check docs/devdocs/00-progress-report.md`。

写进度报告前先给用户看检查结果，确认后才写。两种情况不写文件，只交回结论和偏差：没有进行中的需求；握手 `task` 写「收尾核对」，这份报告随收尾就删了。

## 约束

### 检查约束

- [ ] **必须读取所有 keel 文档后再进行检查**
- [ ] **必须给出偏差报告**，每条偏差写明修复路由
- [ ] **写进度报告前必须询问用户确认**（补用例实现位置除外）
- [ ] 检查结果必须可追溯（显示检查方法）

### 更新约束

- [ ] **不删除记录，不改 01、02 的内容**
- [ ] **不自动修改代码**

### 吸收模式约束

- [ ] **自动补写仅限用例的 `impl`**
- [ ] 无法确定关联的内容标记为"待手动处理"

### 安全约束

- [ ] 不执行未知的 shell 命令

## Skill 协作

| 场景 | 协作 Skill | 说明 |
|------|-----------|------|
| 任务完成后 | `/dev-workflow` | 被调用：任务完成后同步（含 trace） |
| 测试追溯 | `/verify`（用例设计） | 协作：补用例 |
| Bug 修复 | `/bugfix` | Bug 修复后核对 |

## 参考资料

- [absorb-mode.md](references/absorb-mode.md) - 吸收模式详解
- [audit-mode.md](references/audit-mode.md) - 追溯健康度检查
- [trace-mode.md](references/trace-mode.md) - 追溯缺口与提交核对
- [examples.md](references/examples.md) - 使用示例与偏差类型

## 偏差修复路由（调度器功能）

当检测到偏差时，必须在报告中指派下一步修复 Skill：

| 偏差类型 | 修复 Skill | 说明 |
|----------|-----------|------|
| 设计缺失/漂移 | `/system-design`（设计） | 代码有新接口但文档未记录 |
| AC 缺测试 | `/verify`（用例设计） | 行为型验收标准无对应测试用例（按 [义务按档计算](../shared/constraints.md#义务按档计算)） |
| AC 缺任务卡 | `/system-design`（拆任务） | AC 没有任务卡引用 |
| 用例缺实现位置 | `/verify`（运行测试） | 测试跑过并登记后由吸收阶段补；没有测试的交 `/dev-workflow` |
| 任务状态落后 | `/dev-workflow` | sync 只报告状态偏差，开发任务交 dev-workflow 核对；写权见 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义) |
| 卡上登记的提交失效 | `/dev-workflow` | 按当前代码核对后重新登记，sync 只报告 |
| Schema drift | pipeline 的规范回扫 | 产物按新规范查漏补缺；权重低，仅建议不强制 |
| 目标缺 REQ、REQ 缺 AC、确认步骤缺失败 AC，或条目与实现不符 | `/requirements` | sync 只报告，不改需求记录；里程碑验收由 dev-workflow 段末停点按用户实际使用结果登记 |

> **调度器原则**：偏差报告不能只列出问题，必须给出明确的修复路由。

## 调用说明

任务完成后直接运行：

```text
/sync            # trace → audit → check 自动串行 → 显示报告 → 确认更新
```

## 批量确认优化

同一会话内需确认的写入合并为一次确认，而非逐个确认。

## 子 Agent 摘要格式

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回。`output_files` 为 `docs/devdocs/00-progress-report.md`，仅在确认写入后生成，只做检查的内部调用为空。收尾时下一步通常是沉淀经验，沉淀后是 agent-memory（更新）。`summary.details` 私有字段：

```yaml
mode: default
internal_operations: [trace, audit, check, absorb]
trace_results:
  gaps: {}               # keel trace 的缺口：类型 → 编号
  commits_checked: X     # 核对过的提交数
  commits_invalid: X     # 解析不到的提交数
  coverage: "XX%"
  coverage_scope: "post-baseline | unverified | full"
  adoption: {}           # post-baseline 时填：仓名 → 接管提交
audit_results:
  tier_evidence_missing: []   # 缺证据的带档 AC
  open_questions: []
  health_score: "XX%"
deviations:
  total: X
  auto_absorbed: X
  needs_confirm: X
  items: []            # 逐条：偏差、位置、修复 Skill
```

## 下一步

同步完成后，根据偏差报告中的**偏差修复路由**执行对应 Skill。
