---
name: sync
description: 按实现进展更新 keel 状态、追溯关系和归档，处理文档与代码漂移；周期收尾时提取可复用的经验和模式。实施正确性审查用 verify。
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

**最常见用法**: `/sync`（默认 trace+audit+check）、请 `/sync` 归档（归档历史 docs）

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
/sync                    → 默认：trace + audit + check，可带任务范围如 T-01 T-02
/sync 归档 [需求|设计|用例|任务] [版本快照 v1.0.0]  → 归档历史 docs（用户说「归档」进入，可带类别和版本号）
```

**沉淀经验**：用户说「沉淀经验」「提取模式」，或 pipeline close、dev-workflow 批末委托时，按[沉淀经验](references/compound.md)执行，只写 `docs/devdocs/patterns/`。

### 默认模式变更

原 trace、audit、check、absorb 四个子模式已合并到默认模式。无参数调用时自动执行 `trace → audit → check` 串行流程（audit/check 依赖 trace 的输出，因此不再作为独立用户命令）。低风险偏差吸收能力按原 absorb 规则纳入默认流程。

### 内部编排接口（非用户入口）

- `check`：默认流程内置检查，不单独暴露
- `absorb`：默认流程内置低风险吸收，不单独暴露
- `schema-drift`：迁移到 `/verify`（schema 漂移），sync 仅在 health report 合并 verify 产出的 drift 结果

### 模式对比

| 用户入口 | 检查 | 自动更新 | 用户确认 |
|----------|------|----------|----------|
| `/sync` | ✅ trace+audit+check | ✅ 低风险吸收/状态更新 | ✅ 写入前 |
| `/sync` 归档 | ✅ 归档条件 | ✅ 归档文件 | ✅ 全部 |

## 核心理念

### 文档与代码的关系

```text
文档定义（计划）          代码实现（实际）
     │                        │
     ├── F-XXX 目标      ←→   ├── 功能模块
     ├── AC-XXX 验收标准 ←→   ├── 业务逻辑
     ├── T-XX 开发任务   ←→   ├── 代码提交
     └── UT/IT/E2E 测试  ←→   └── 测试文件
```

**基线项目的追溯范围**：项目存在 `docs/devdocs/00-baseline.md` 时，追溯矩阵与覆盖率必须标注
`coverage_scope: post-baseline` 并写明 `adoption_commit`——追溯从接管点之后开始，基线前的存量
代码不在 F→REQ→AC→测试 链路内。不标注会把局部覆盖率误报成全系统覆盖率。

**核心原则**：
- 文档是计划，代码是实现
- 偏差是正常的，关键是及时同步
- 同步应该双向：文档→代码（指导）、代码→文档（记录）

### 同步时机

| 时机 | 同步内容 |
|------|----------|
| 任务完成后 | 按最新测试报告更新追溯矩阵；任务状态落后列入偏差报告 |
| Sprint 结束 | 全量检查、进度报告 |
| 需求变更后 | 核对追溯状态；需求修订交 `/requirements` |
| 代码审查后 | 设计决策变更列入偏差报告，交 `/system-design` |

## 工作流程

```text
1. 读取 keel 文档
   │
   ▼
2. 扫描代码库（工作区状态）
   ├── 检查文件是否存在（Glob）
   ├── 读 05-test-report.md 的测试结果（只采用能对应到本项测试的条目；没有对应结果时报告「未核实」，状态不改，不自己跑）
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
4. 生成偏差报告
   │
   ▼
5. 询问用户确认更新
   │
   ▼
6. 更新文档
```

**重要**：检查基于**当前工作区状态**，而非仅依赖 git 提交历史。

## 模式详解

### 默认模式（trace → audit → check 自动串行）

无参数调用时自动执行三段流程：

1. **trace 阶段**：校验追溯矩阵的「变更来源」列（⛔ 不扫描代码——代码里没有 keel 编号）。详见 [trace-mode.md](references/trace-mode.md)
2. **audit 阶段**：检测编号体系完整性，防止文档维护债积累。检查 AC 覆盖、F 任务闭环、INS 转化、孤立编号、**带档 AC 取证、needs review 未闭合项报龄**。详见 [audit-mode.md](references/audit-mode.md)
3. **check 阶段**：输出偏差报告与 health report；schema drift 只合并已有的 verify（schema 漂移）结果，没有时按 [health-scoring](references/health-scoring.md) 不计该项。

> audit/check 依赖 trace 的扫描结果，因此自动串行执行，不再作为独立子命令。

### 默认吸收规则

从"检查员"进化为"记录员"，支持代码优先开发路径。低风险偏差自动吸收，其余列入偏差报告。自动包含 trace 步骤。

详见 [absorb-mode.md](references/absorb-mode.md)

### 文档归档

支持所有文档类型的归档，控制文档膨胀，同时保留历史记录便于追溯：

| 文档类型 | 归档条件 | 归档文件 |
|---------|---------|---------|
| 需求 | 功能已完成/已废弃 | `archive/01-requirements-archive.md` |
| 设计 | 关联功能已归档 | `archive/02-system-design-archive.md` |
| 测试 | 关联 AC 已归档 | `archive/03-test-cases-archive.md` |
| 任务 | 状态为已完成 | `archive/04-dev-tasks-archive.md` |

归档时支持级联：归档 F-001 时可同时归档关联的设计/测试/任务。

详见 [archive.md](references/archive.md)

## 同步命令

### 完整同步（默认）

```bash
/sync
# 流程: trace 扫描 → audit/check → 自动吸收低风险 → 确认写入 → 更新文档
```

## 输出文件

### 进度报告

生成 `docs/devdocs/00-progress-report.md`，包含偏差汇总、下一步建议；任务进度只链接 `.keel/bin/keel task list`，不复制数字。

> **注意**：低风险吸收按[吸收规则](references/absorb-mode.md#吸收规则)自动写入；其余更新和进度报告先返回检查结果、等用户确认，未确认时不写。

### 文档更新

| 文档 | 更新内容 |
|------|----------|
| `04-dev-tasks.md` | 执行检查清单 |
| `03-test-cases.md` | 追溯矩阵状态、测试通过状态 |

## 约束

### 检查约束

- [ ] **必须读取所有 keel 文档后再进行检查**
- [ ] **必须生成偏差报告**
- [ ] **更新文档前必须询问用户确认**（吸收模式低风险除外）
- [ ] 检查结果必须可追溯（显示检查方法）

### 更新约束

- [ ] **不自动删除文档内容，只标记状态**
- [ ] **不自动修改代码，只更新文档**
- [ ] 更新时记录时间戳

### 吸收模式约束

- [ ] **低风险吸收仅限状态字段更新**
- [ ] 无法确定关联的内容标记为"待手动处理"

### 安全约束

- [ ] 不执行未知的 shell 命令

## Skill 协作

| 场景 | 协作 Skill | 说明 |
|------|-----------|------|
| 任务完成后 | `/dev-workflow` | 被调用：任务完成后同步（含 trace） |
| 测试追溯 | `/verify`（用例设计） | 协作：校验与补齐追溯矩阵「变更来源」列 |
| Bug 修复 | `/bugfix` | Bug 修复后更新文档 |

## 参考资料

- [absorb-mode.md](references/absorb-mode.md) - 吸收模式详解
- [audit-mode.md](references/audit-mode.md) - 追溯健康度检查
- [trace-mode.md](references/trace-mode.md) - 追溯矩阵「变更来源」校验与补齐（⛔ 不扫代码）
- [archive.md](references/archive.md) - 任务归档功能
- [examples.md](references/examples.md) - 使用示例与偏差类型

## 偏差修复路由（调度器功能）

当检测到偏差时，必须在报告中指派下一步修复 Skill：

| 偏差类型 | 修复 Skill | 说明 |
|----------|-----------|------|
| 设计缺失/漂移 | `/system-design`（设计） | 代码有新接口但文档未记录 |
| AC 缺测试 | `/verify`（用例设计） | 行为型验收标准无对应测试用例（按 [义务按档计算](../shared/constraints.md#义务按档计算)） |
| F 缺任务闭环 | `/system-design`（拆任务） | 目标无关联开发任务 |
| 任务状态落后 | `/dev-workflow` | sync 只报告状态偏差，开发任务交 dev-workflow 核对；写权见 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义) |
| 追溯矩阵「变更来源」缺失或失效 | `/sync` | Commit 2 漏写或 sha 失效，trace 阶段校验补齐 |
| Schema drift | pipeline 的规范回扫 | 产物按新规范查漏补缺；权重低，仅建议不强制 |
| 01 的 F/REQ/AC 条目偏差 | `/requirements` | sync 只报告，不改写 01 条目；§2.5 里程碑验收状态只报告，由 dev-workflow 段末停点按用户实际使用结果登记 |

> **调度器原则**：偏差报告不能只列出问题，必须给出明确的修复路由。

## 调用说明

任务完成后直接运行：

```text
/sync            # trace → audit → check 自动串行 → 显示报告 → 确认更新
```

> 默认模式已将 trace、audit、check 和低风险吸收合并为自动串行流程，无需手动分步调用。

## 批量确认优化

同一会话内需确认的写入按文档合并为一次批量确认，而非逐个确认；低风险吸收不需确认。

## 子 Agent 摘要格式

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回。`output_files` 为 `docs/devdocs/00-progress-report.md`，仅在确认写入后生成，只做检查的内部调用为空。收尾时下一步通常是沉淀经验，沉淀后是 agent-memory（更新）。`summary.details` 私有字段：

```yaml
mode: default | archive
internal_operations: [trace, audit, check, absorb]
trace_results:
  sources_checked: X     # 校验过的「变更来源」条数
  sources_invalid: X     # sha 失效或待补齐的条数
  coverage: "XX%"
  coverage_scope: "post-baseline | full"    # post-baseline 时必填 adoption_commit
  adoption_commit: ""                        # coverage_scope 为 post-baseline 时填
audit_results:
  orphan_ids: []
  missing_tests: []
  health_score: "XX%"
deviations:
  total: X
  auto_absorbed: X
  needs_confirm: X
```

## 下一步

同步完成后，根据进度报告中的**偏差修复路由**执行对应 Skill。
