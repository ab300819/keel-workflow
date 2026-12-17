---
name: dev-tasks
description: 把 keel 系统设计拆为有依赖、验收标准和追溯关系的开发任务。执行任务用 dev-workflow。
allowed-tools: Read, Write, Glob, Grep, AskUserQuestion, TodoWrite, Bash
metadata:
  patterns: [generator]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 开发任务

>

> 视角：项目经理 — 关注任务粒度合理性、依赖可行性与交付优先级，而非技术偏好。

将系统设计分解为可执行、可追踪的开发任务。

## 语言规则

- 支持中英文提问
- 统一中文回复
- 使用中文生成文档

## 触发条件

- 用户已完成系统设计和测试用例
- 用户要求拆分开发任务
- 用户需要迭代/Sprint 规划
- 来自 `/feature`、`/bugfix`、`/insights` 的增量需求

## 前置条件

- 需求文档：`docs/devdocs/01-requirements.md`
- 系统设计文档：`docs/devdocs/02-system-design.md`
- 测试用例文档：`docs/devdocs/03-test-cases.md`
- 如不存在，建议先运行前置阶段

## 快速开始

**一句话**: 将系统设计拆分为可执行的开发任务，按 🔴🟡🟢⚪ 分层标记（层级为风险输入），并提议初始 `review_profile`（执行强度由 review_profile 决定）。

**最常见用法**: `/dev-tasks`。想少确认几步直接说，不必记参数。

**不适合?** 执行任务→`/dev-workflow`，设计还没做→`/system-design`

## 运行模式

```bash
/dev-tasks                  → 标准模式（逐步确认）
/dev-tasks --realign[=scope] → 规范升级回扫（任务结构/字段差距补齐；不改任务状态）。详见 [references/realign.md](references/realign.md)；推荐 `/pipeline realign`
```

### 快速档（`ceremony: fast`）

- 不询问任务粒度等偏好，由 agent 自定，但必须交代（[`task/normalized-intent-shape`](../shared/constraints.md) 的 `fast` 交代要求）：最终确认摘要和 `04-dev-tasks.md` 开头逐项列出自定的粒度、TDD 分层、`review_profile` 初值，每项写「选了什么 + 依据」
- 仅保留最终写入前的 1 次确认
- **档位由编排层下传的 `ceremony` 决定**（[`task/intent-normalization`](../shared/constraints.md)）：`fast` → 本节；`standard`（缺省）/ `deep` → 标准模式。
  ⛔ 不得自行解读用户原话来判档——归一化是编排层的职责，子 Agent 只读归一化字段。

## 工作流程

1. **读取文档**：加载所有前置阶段文档
2. **识别组件**：将系统模块映射为任务
3. **TDD 分层**：对每个任务分类层级（🔴🟡🟢⚪）作为风险输入，按[任务分层](#任务分层)规则标记，并提议初始 `review_profile`
4. **定义依赖**：建立任务执行顺序
5. **评估范围**：确保任务粒度合适；重构类任务（拆分、搬移、不改行为）按文件或模块合卡、一人连做，⛔ 不把同一文件切成多张串行卡——成本大头在串行 rebase 和重复验证，不在卡大小
6. **生成任务文档**：按层级分组输出，每个任务包含执行步骤参考（实际强度由 `review_profile` 决定，S1~S11 完整矩阵见 `dev-workflow` execution-flow）：
   - 🔴 核心逻辑（通常 audit/guarded）：红→绿→重构三步参考（`TDD 执行步骤` 区块）
   - 🟡 接口层（通常 guarded）：红→绿两步参考（`TDD 执行步骤（推荐）` 区块）
   - 🟢 UI 层（通常 fast/guarded）：实现→验证→补测试（普通执行步骤）
   - ⚪ 基础设施（通常 fast）：`TDD 模式 = ⚪ 不适用` → **S4/S5 退化**（不先写断言与红验），实现后由验证手段确认；⛔ S2/S3 与 S6/S7 不退化
   - 参照 [templates/task-template.md](templates/task-template.md) 各层级示例
7. **用户确认**：获得批准
8. **加载到 TodoWrite**：可选，添加任务到追踪列表

## 上下文管理

### 分批原则

按目标（F-XXX）分批设计任务，每批完成一个目标的全部任务拆分。

### 质量锚点

- 首个目标的任务列表作为**质量锚点**
- 每个新目标开始前，回顾首批任务的详细程度（TAR 字段完整性、文件路径具体性、依赖关系明确性）
- 若当前批次详细程度明显低于锚点，立即补充

### 一致性自检

每个目标的任务设计完成后，对比检查：

## 输出文件

**主文件**：`docs/devdocs/04-dev-tasks.md`。其「任务状态」节是 keel 生成区，汇总全部分册的任务，分册不设生成区。本 skill 只写任务定义，状态字段不进定义块（见 [§ 任务台账协议](../shared/constraints.md)）。

### 文档拆分规则

任务多到单文件难以浏览，或涉及多个独立模块时，按 [`confirm/route-proposal`](../shared/constraints.md) 提议拆分并附依据，在最终确认里裁定。

**拆分方式**：

```text
docs/devdocs/
├── 04-dev-tasks.md              # 主文档：任务概览、依赖图、执行检查清单
├── 04-dev-tasks-infra.md        # 基础设施任务
├── 04-dev-tasks-core.md         # 核心逻辑任务
├── 04-dev-tasks-api.md          # 接口层任务
└── 04-dev-tasks-test.md         # 测试任务
```

### 任务归档

已完成任务过多时归档到 `04-dev-tasks-archive.md`。

详见 [templates/archive-rules.md](templates/archive-rules.md)

## 任务设计原则

每个任务必须满足 **TAR 原则**：

| 原则 | 说明 | 必需内容 |
|------|------|----------|
| **可测试 (Testable)** | 可通过自动化或手动测试验证 | 测试方法和预期结果 |
| **可验收 (Acceptable)** | 有明确的验收标准 | 具体、可量化的完成标准 |
| **可审查 (Reviewable)** | 可独立进行代码审查 | Review 要点 |

## 任务分层

根据任务类型分层。层级**仅作风险输入之一**——实际 `review_profile` 按下方[风险分类器](#review_profile-初始提议风险分类器)组合信号确定，执行强度由 `review_profile` 决定（S1~S11 完整矩阵见 dev-workflow execution-flow）：

| 层级 | 标签 | 建议初始 review_profile | 说明 |
|------|------|------------------------|------|
| **核心逻辑** (Service/Domain) | 🔴 | audit（含高风险信号时）/ guarded | 测试先行，完整独立审查 |
| **接口层** (Controller/API) | 🟡 | guarded | 建议测试先行 |
| **UI 层** (Component/View) | 🟢 | fast / guarded | 可实现后补；有跨模块契约时升 guarded |
| **基础设施** (DB/Config) | ⚪ | fast（仅非运行时·非安全）/ audit（schema 迁移/部署） | 集成测试验证 |

### review_profile 初始提议(风险分类器)

拆分时为每个任务提议初始 `review_profile`(dev-workflow 执行时可按实际 diff 升档):

- **audit** 信号(任一):不可逆数据变更/schema 迁移、安全/认证/权限/密钥、PII/隐私/合规、钱/支付、外部不可逆副作用(邮件/短信/webhook/队列/三方写)、共享核心 API 或被大量模块依赖的模块、复杂算法、线上事故热修、并发/事务、依赖/lockfile/运行时升级、CI/测试框架/质量门自身、生产配置/IaC/部署/特性开关/限流/缓存/重试/幂等/超时、序列化/DTO/协议兼容、高流量热路径、依赖链根节点。
- **guarded** 信号(任一):有分支的新行为、公开/对外接口、跨模块契约、行为边界不清的新测试。
- **move** 信号:任务为拆分/搬移且声明行为不变 → 提议 `move`；执行期判定不过升 `guarded`（见 [constraints.md](../shared/constraints.md) 四档表）。
- **fast**(默认):配置(仅非运行时·非安全·非部署)、文案、样式、有覆盖的内部重构、文档、无下游叶子。
- 以上信号是提议参考,不是计数规则:按 [`confirm/route-proposal`](../shared/constraints.md) 为每个任务提议档位并写依据(命中哪些信号、为什么够或不够升档),在最终确认摘要里由用户裁定;无确认点时拿不准是否命中 audit 信号就取 audit。

## 设计稿关联

当 `01-requirements.md` 中存在 `## 设计资产`（design_context）时，任务定义增加设计信息：

| 任务层级 | 设计稿关联 |
|----------|-----------|
| 🟢 UI 层 | **必须**：标注 design_ref（关联设计稿页面/组件，如 D-01:登录页） |
| 🟡 接口层 | **推荐**：标注驱动接口设计的设计稿页面 |
| 🔴 核心逻辑 | 不适用 |
| ⚪ 基础设施 | 不适用 |

- 组件库引用：🟢 UI 任务必须在 `UI 约束` 中列出使用的组件库组件
- 无 design_context 时：上述字段留空，不阻塞任务生成

> design_context schema 定义见 [requirements/references/design-context.md](../requirements/references/design-context.md)

## 约束

### 阶段边界约束（最高优先级）
- [ ] **⛔ 禁止继续：文档阶段不得产出实现代码（源代码、脚本、配置变更）**（恢复方式：使用 /dev-workflow 执行编码）
- [ ] 产出文档遵守 [`gate/marker-scope`](../shared/constraints.md)：正文不用门控标记与装饰性 emoji，禁令直接写成文字（如「不得…」）；本文件写给 agent 的指令原句不抄进产出文档
- [ ] Bash 工具仅用于只读操作（如查看目录结构）与 `.keel/bin/keel` 命令，不得执行代码修改
- [ ] **⛔ 禁止继续：生成/更新文档未在顶部写入 `generated_by / spec_version / generated_at` 三字段 YAML frontmatter**（恢复方式：按 [templates/task-template.md](templates/task-template.md) 顶部示例补齐；spec_version 常量见 [references/realign.md](references/realign.md)）

### 基础约束

- [ ] **必须指定任务依赖**
- [ ] **必须按依赖排序，不能有循环依赖**
- [ ] **文件路径必须具体，不能写"相关文件"**
- [ ] **必须提供依赖关系图**
- [ ] 优先级：P0（阻塞）、P1（重要）、P2（次要）
- [ ] 任务编号由工具分配，形如 `T-1`（不补零；存量的补零编号如 `T-01` 仍有效）：每张新任务先执行 `.keel/bin/keel task add --title "<标题>" --source dev-tasks [--depends <编号,…>] [--profile <档>] [--milestone M-XXX] [--layer <层>]`，用它输出的编号写定义块。依赖与 review_profile 只存在状态里（生成区显示），定义块属性表不写。⛔ 不自行扫描最大编号
- [ ] 首次生成：项目没有 `docs/devdocs/state/`、也没有 `tasks.v2` / `backlog.v2` 文档时（新项目），先按模板写出带生成区标记的 `04-dev-tasks.md`，再执行一次 `.keel/bin/keel init`，然后才 `task add`；init 后同样询问是否安装 git pre-commit hook（命令见 [realign 迁移步骤 4](../pipeline/references/realign.md)）；有 v2 文档时 ⛔ 不 init，改走 `/pipeline realign`（`.keel/bin/keel migrate`）。工具未就绪或被拦见 [§ keel 工具](../shared/constraints.md#keel-工具)
- [ ] 后批次任务详细程度不低于首批次（TAR 完整性、路径具体性、粒度一致性）

### 需求追溯约束

- [ ] **每个任务必须关联 (`F-XXX` + `AC-XXX`) 或 `CON-XXX`**
- [ ] **编码类任务必须关联测试用例 (`UT/IT/E2E-XXX`)**，来自 `03-test-*.md`
- [ ] **非编码类任务**（只关联制品型：带档 AC 或存量 `CON`，见 [义务按档计算](../shared/constraints.md#义务按档计算)）不强制测试编号，但「测试方法」必须给出**可复核的通过 / 失败判据**（⛔ 不接受「检查配置正确」这类无判据表述），并标 `TDD 模式 = ⚪ 不适用`
- [ ] **TDD 执行步骤引用 AC 编号与测试编号的要求，仅适用 `TDD 模式 ≠ 不适用` 的任务**
- [ ] ⛔ **有用户可观测行为的任务不得用带档 AC 或存量 `CON` 绕过行为型 `AC`**。判不准时默认走行为型 `F+AC`

**什么是非编码类任务**：工作内容是改配置、加资源、调元数据、改文案、删权限声明——**没有可写测试的业务逻辑**。上架合规、日志规约、安全基线、构建守卫都属于这类。它们关联 `01-requirements.md` 的 `CON-XXX`（存量约束编号），新写的约束是 F 下带档的 AC（`可执行` / `人工`），落 `04-dev-tasks-infra.md`。

> ⛔ **反模式**：用「缺了会导致 AC-001~AC-004 全部失败」这类间接论证给配置任务挂 `AC`。
> 那不是追溯，是修辞——它让追溯矩阵看起来满，实际指向的是别的需求。

### TAR 原则约束

TAR 原则详述和具体性检查标准详见 [references/tar-rubric.md](references/tar-rubric.md)，执行时按需加载。

- [ ] **每个任务必须包含测试方法**（如何验证）
- [ ] **每个任务必须包含验收标准**（可量化的完成标准）
- [ ] **每个任务必须包含 Review 要点**（代码审查关注点）

### Generator 自检（用户确认前自动执行）

在呈现给用户确认前，加载 [references/tar-rubric.md](references/tar-rubric.md) 并自动验证：

自检不通过项自动修复后再呈现用户，不增加用户交互步骤。

### 分层约束

- [ ] **核心逻辑任务标记 🔴**；`audit` 档（通常来自 🔴/高风险信号组合）走完整独立审查（红→绿→重构）；`guarded` 档走推荐独立审查
- [ ] **接口层任务标记 🟡**；通常提议 `guarded`，含推荐 TDD 执行步骤（红→绿）
- [ ] UI 层任务标记 🟢；通常提议 `fast` 或 `guarded`，执行步骤为：实现→验证→补测试
- [ ] 基础设施任务标记 ⚪；非运行时/非安全配置提议 `fast`，schema 迁移/部署提议 `audit`，执行步骤为：实现→集成测试验证
- [ ] **测试断言必须引用 AC，禁止从实现代码反推测试**
- [ ] **任务文档必须按层级分组输出**（基础设施→核心逻辑→接口层→UI 层）
- [ ] **每个任务的属性表必须包含 `TDD 模式` 行**
- [ ] **每个任务必须带 `review_profile`**（`fast` | `guarded` | `audit`，按上述风险分类器提议），经 `task add --profile` 写入状态

### 执行约束

- [ ] **任务执行必须使用 `/dev-workflow`**
- [ ] 禁止跳过 dev-workflow 直接写代码（会导致追溯失效）
- [ ] 任务完成后必须执行 `/sync`

## 增量任务管理

### 来源

| 来源 Skill | 触发场景 | 操作 |
|-----------|---------|------|
| `/feature` | 新增功能需求 | 追加任务到列表 |
| `/bugfix` | Bug 修复需求 | 插入高优先级任务 |
| `/insights` | 改进建议确认 | 追加任务到列表 |

### 增量操作

- **新增任务**：先 `.keel/bin/keel task add` 拿编号，再把定义块追加到任务列表末尾；已有编号不重排
- **插入任务**：高优先级任务插入合适位置
- **更新依赖**：`.keel/bin/keel task set <id> --depends <编号,…>`，同时更新依赖关系图
- **状态**：本 skill 不写；由 `/dev-workflow`、`/sync` 经 keel 命令推进
- **回填 design_ref**：当 design_context 新增/更新后，由编排器触发扫描已有 🟢 UI 任务，按 D-XX 匹配补标 design_ref 和组件库映射

### design_ref 回填规则

由编排器在 post-tasks 阶段委托调用（详见文末[编排器接口](#编排器接口)）。

- 扫描 04-dev-tasks.md 中所有 🟢 UI 层任务
- 已有 design_ref 的任务跳过（幂等保护）
- 按任务关联的 REQ/AC 与 design_context.references[] 的 pages/描述做语义匹配，标注对应 D-XX
- 无法匹配的任务不写 design_ref，在任务备注中标注"⚠️ 待绑定设计稿"，由用户手动绑定
- 同时补充 component_library 中的组件映射（如有）

## 完成后操作

用户确认任务文档后：
1. 询问用户是否开始开发
2. 如是，使用 TodoWrite 添加所有任务到追踪列表
3. 建议从第一个任务开始，或使用批量模式：`/dev-workflow T-1~T-XX`
4. **执行任务时必须使用 `/dev-workflow`**
5. 支持按目标（`F-XXX`）或需求条目（`REQ-XXX`）批量执行

> **重要**：直接写代码而不使用 dev-workflow 会导致追溯矩阵的「变更来源」列不被写入，
> 使 `/sync` 无法自动追溯，破坏文档↔代码的闭环。

## 参考资料

- [templates/task-template.md](templates/task-template.md) - 完整任务文档模板
- [templates/archive-rules.md](templates/archive-rules.md) - 任务归档规则

## 子 Agent 摘要格式

当本 Skill 作为子 Agent 运行时，返回以下结构化摘要：

```yaml
skill: dev-tasks
status: success | failed | partial
summary:
  headline: "任务拆分完成，10 个任务（4🔴 3🟡 2🟢 1⚪）"
  details:
    tasks_created: X
    task_range: "T-1~T-10"
    layers:
      core: X      # 🔴
      api: X       # 🟡
      ui: X        # 🟢
      infra: X     # ⚪
blockers: []
output_files:
  - docs/devdocs/04-dev-tasks.md
new_ids:
  tasks: [T-1~T-10]
next_recommended:
  skill: verify
  args: "--readiness"
```

## 下一步

完成后建议使用 `/dev-workflow` 执行开发任务。

> **提示**：文档变更较大时，建议运行 `/agent-memory` 同步记忆文件。

## 协作 Skill

| 场景 | Skill |
|------|-------|
| 执行开发任务 | `/dev-workflow` |
| 同步文档状态 | `/sync` |
| 新增功能需求 | `/feature` |
| 修复 Bug | `/bugfix` |

## 编排器接口

> 以下模式由编排器（pipeline）内部调用，用户通常不需要直接使用。

```bash
/dev-tasks --backfill-design → 回填 design_ref（由 pipeline design 委托）
```
