# 任务执行流程详解

各层级任务的详细执行流程。**所有模式（含单任务）均通过双 Agent 模型执行：Test Agent 写骨架+测试 → 编排器红色验证 → Impl Agent 写实现+重构 → 编排器完成检查+提交**。文档同步（/sync + Commit 2）由编排器调度：Commit 1 逐任务，Commit 2 每批一次，见 [task-orchestration.md § 原子提交规则](task-orchestration.md#原子提交规则)。

## 目录

- 步骤状态追踪
- 批量编排流程
- 统一任务执行流程
- 任务完成流程
- 提交信息格式
- TodoWrite 集成

## 步骤状态追踪

执行流程中，每步完成后记录状态标记（含 S1.5 Sprint Contract），用于断点恢复时精确定位：

| 步骤 | 对应流程 | 执行者 | 状态标记 |
|------|----------|--------|----------|
| S1 | 读取任务定义 | 编排器 | `task_loaded` |
| S1.5 | Sprint Contract 协商 | Test Agent + 编排器审核 | `contract_agreed` |
| S2 | 生成接口骨架 | Test Agent | `skeleton_interface` |
| S3 | 生成测试骨架 | Test Agent | `skeleton_test` |
| S4 | 编写测试断言（约束于 Contract） | Test Agent | `red_assertions` |
| S5 | 红色验证（确认测试全部失败） | 编排器 | `red_verified` |
| S6 | 实现代码 | Impl Agent | `green_impl` |
| S7 | 重构优化 | Impl Agent | `refactored` |
| S8 | 验证 AC 满足度（逐条完备性 + 声称 vs 实际 diff） | 编排器 | `ac_verified` |
| S9 / Phase 1~3 | 对抗式验证（内置角色演绎） | 编排器 | `int_review_state` ∈ {INT_REVIEWED, INT_UNRESOLVED} |
| S9 / Phase 4 | 外部对抗审查（audit inline；fast/guarded 延后到 `/verify --review-drain`） | 编排器（embedded-headless 调度器） | `ext_review_state` ∈ {EXT_REVIEWED, EXT_UNRESOLVED, EXT_BLOCKED} |
| S10 | 更新自描述 | 编排器 | `self_describe_done` |
| S11 | 提交代码 | 编排器 | `committed` |
| S12 | 追溯同步 + 知识沉淀 | 编排器 | `synced` |

**断点恢复**：检测到中断时，根据状态标记判定续做 Agent（Test Agent / 编排器 / Impl Agent），从上一个已完成步骤的下一步继续。详见 [task-orchestration.md](task-orchestration.md) 续做模式信号表。

**记录方式**：通过 TodoWrite 跟踪当前步骤状态。批量模式下，编排器维护每个任务的步骤状态。

## 批量编排流程

批量模式（含依赖扩展后 >1 任务的单任务请求）的外层编排流程。纯单任务（队列长度=1）跳过拓扑排序和检查点文件，但**不跳过后置测试校验**——单任务末尾运行 `/test-run --affected`（受变更影响的测试），若 affected 无匹配则回退 `/test-run --trace`：

```
┌─ 外层编排（编排器，轻量上下文）─────────────────────┐
│                                                    │
│  1. 批量指定符解析                                  │
│     └── T-XX~T-YY / F-XXX / REQ-XXX / --all        │
│                    │                                │
│                    ▼                                │
│  2. 依赖解析 + 拓扑排序                             │
│     └── 递归收集依赖 → 已完成跳过 → DAG → 排序     │
│                    │                                │
│                    ▼                                │
│  3. 逐任务循环                                      │
│     ┌──────────────────────────────────────┐       │
│     │  a. 断点检测 + 认领（status 进行中）  │       │
│     │  b. Test Agent（Task）：骨架+测试    │       │
│     │  c. 红色验证（编排器确认测试全失败） │       │
│     │  d. Impl Agent（Task）：实现+重构    │       │
│     │  e. 完成检查+对抗验证+Commit 1       │       │
│     │  f. keel 写状态/commits              │       │
│     │  g. （/sync + Commit 2 批末一次）    │       │
│     │  h. 写检查点文件                     │       │
│     └──────────────────────────────────────┘       │
│                    │                                │
│                    ▼                                │
│  4. 后置测试校验（至少 1 个任务成功完成时触发）     │
│     ├── 批量模式：/test-run --trace（全量+追溯）  │
│     ├── 单任务模式：/test-run --affected         │
│     │    └── --affected 无匹配 → 回退 /test-run --trace │
│     └── --skip-trace="<原因>" → 跳过并经 keel 登记   │
│                    │                                │
│                    ▼                                │
│  5. 批量执行报告                                    │
│                                                    │
└────────────────────────────────────────────────────┘
```

> 详见 [task-orchestration.md](task-orchestration.md)

## 统一任务执行流程

所有任务遵循相同步骤，`review_profile`（fast / guarded / audit / move）决定各步骤的强制程度；层级标签 🔴🟡🟢⚪ 仅作风险分类器输入，用于决定 review_profile，不直接决定矩阵强制程度：

| 符号 | 含义 |
|------|------|
| ■ | 必须执行 |
| ■* | 条件必须：满足条件时升级为 ■（不得跳过） |
| □ | 推荐执行（跳过时记录原因） |
| ○ | 可选 |

**■\* 条件升级规则**：当任务**存在测试骨架或测试文件**（S3 已产出）时，S4「编写测试断言」和 S5「红验」自动升级为 ■。只有在明确决定不产出测试（S3 为 ○ 或跳过）时才允许退化为 □/○。

任务卡的 `TDD 模式` 字段即该条件的声明位：

| `TDD 模式` | S4/S5 | 含义 |
|---|---|---|
| 🔴 / 🟡（测试先行 / 推荐先行）| ■ | 先写断言 → 红验 → 再实现 |
| **⚪ 不适用** | **□** | **不先写断言**；S6 实现后由 S3 产出的验证手段确认（`⚪ 基础设施` 的常见形态）|

⛔ `⚪ 不适用` **不等于「没有验证」**——S2/S3 仍为 ■，产出物是**验证手段**（测试文件，或可复核的验证命令 / 核对步骤）；S8 的证据就是它的实际执行结果。

**只关联制品型（带档 AC 或存量 CON）的任务**按任务卡「测试方法」取证（质量地板第 4 条，见 [constraints.md](../../shared/constraints.md#义务按档计算)）：
- 测试方法是可执行的命令 / 脚本（`档 = 可执行`）→ S3 产出的验证命令在**改动前跑一次（应失败）、改动后跑一次（应通过）**，两次实际输出即证据。这不是 S4/S5 的断言红验，⛔ 不为它另写断言
- 测试方法是人工核对（`档 = 人工`）→ 留人工核对记录（谁、何时、观察到什么）

⛔ 本 skill 不解析 AC / CON 的类别与语义，只执行任务卡写明的测试方法。

### 强制程度矩阵

> `move` 档：S5 红验按下方失败回退表的例外行（测试应全绿），独立审查整体不做，其余步骤同 fast；完成门见 [constraints.md §完成门](../../shared/constraints.md)。

| 步骤 | fast | guarded | audit |
|------|:---:|:---:|:---:|
| S1 读任务 / S1.5 Contract | ■ | ■ | ■ |
| S2/S3 骨架 + 测试骨架(双 Agent) | ■ | ■ | ■ |
| S4/S5 编写断言 + 红验(测试冻结) | ■* | ■* | ■* |
| S6/S7 实现 + 重构 | ■ | ■ | ■ |
| 质量地板 5 条 | ■ | ■ | ■ |
| S8 完成检查(AC 完备表) | ■(证据摘要) | ■ | ■(完整矩阵) |
| S9 前置验证 / Phase 1~3 内审 / Phase 4 外审 | 按 [constraints.md § review_profile 四档](../../shared/constraints.md) | 同 | 同 |
| S10 自描述 / S11 Commit 1 | ■ | ■ | ■ |
| UI Phase 2-UI 自查(仅 UI 任务) | 按 ui-quality-checklist.md(不随 profile 变) | 同 | 同 |

> **为什么 `S4/S5` 与 `S6/S7` 分两行**：上方 ■\* 规则允许 S4/S5 在「不产出测试」时退化，而 `S6 = 实现代码`——
> 无论哪种 `TDD 模式`，**实现都不可跳过**。合成一行会让「不先写测试」被读成「可以不实现」。

### 🟢 UI 层旁路补充

🟢 UI 层在统一 11 步流程之上追加 Phase 2-UI（UI 质量自查），完整审查清单 + 与 `/verify --ui` 边界 + UI 验收清单生成规则见 [ui-quality-checklist.md](ui-quality-checklist.md)。本文件不重复转述。

### 失败回退目标

> 时序与 Agent 归属见上文「步骤状态追踪」表（`执行者` 列），强制程度见「强制程度矩阵」。本节只定义**各门失败时回退到哪一步**——这是那两表未覆盖的唯一信息。原 88 行 ASCII 流程图已删除：其余内容（步骤序列 / Agent 边界 / 信息屏障 / 层级标记）在两表与 SKILL.md 已有，且图内层级标记自陈为「示意分类、非权威」。

| 门 | 失败情形 | 回退目标 |
|----|---------|---------|
| S5 红验 | 新测试意外通过（测试无效） | Test Agent 修复测试 |
| S5 红验 | 出现基线外的新失败（骨架破坏存量功能） | Test Agent 修复骨架 |
| S5 红验（例外） | `move` 档，或表征测试（期望值取自基线） | 测试提交上应全绿，「意外通过」不适用；冻结、不可变、注错规则不变 |
| S6 绿验 | `skipped/todo` 计数 > 0（质量地板 1） | Test Agent 补齐断言（豁免须在任务文档登记原因） |
| S6 绿验 | 实现修复超过重试上限（默认 3 次） | 报告 `test_defects` 并停止，交用户确认 |
| S8 完成检查 | AC 缺证据 / 违反分级矩阵 / 遗漏实现 / 大块 diff 无关联 | S6 补实现，或 S4 补测试 |
| S9 对抗式验证 | Blocker 未解 | 就地修复后重新验证，不跨步回退 |
| S10 前 | 测试文件被 Impl Agent 修改 | ⛔ 禁止提交（测试冻结 = 质量地板 2） |

- 红验基线比较的完整判定见 [task-orchestration.md](task-orchestration.md)。
- 信息屏障（Impl Agent 不可读 `03-test-*.md`、不可改测试文件）见 [SKILL.md](../SKILL.md) 约束节。

> **跳过记录**：□ 或 ○ 步骤被跳过时，把 `跳过: 步骤X（原因）` 写进 `audit/<T-XX>/`，经 keel 挂 `record` 链接（命令见 [SKILL.md § 任务台账](../SKILL.md#任务台账流程状态的唯一载体)；⛔ 不写进提交信息）。

## 任务完成流程

所有任务遵循统一完成流程，独立审查（Phase 1~3+4）的触发时机因 review_profile 而异：

1. **确认测试状态**：检查 Impl Agent 测试结果（全部通过）
2. **确认双 Agent 隔离**：Test Agent 产出测试文件未被 Impl Agent 修改（diff 校验）
3. **检查重构**（audit/guarded: ■；fast: □）：代码是否经过优化
4. **验证验收标准（S8 完备性）**：
   - 输出 AC 检查表（编号/AC 类型/证据类型/代码或测试位置/判定），证据组合按 [verification-flow.md §AC 完备性](verification-flow.md#ac-完备性s8-权威定义) 的 **AC 类型 × 证据类型分级矩阵**判定（不再使用单一白名单；强制性约束见 [SKILL.md §完成检查约束](../SKILL.md#完成检查约束)）
   - 执行声称 vs 实际 diff 交叉验证（对比 AC 列表与 `git diff`）
   - 任一 AC 缺证据 / 分级矩阵不满足 / 声称满足但 diff 无变更 / 未关联 AC 的大块变更 → ⛔ 回到对应步骤修复
5. **前置验证（按 review_profile 决定）**：
   - guarded/audit：`/verify --impl`（AC 满足度 + 设计一致性 + 追溯）；🟢 UI 任务额外：有设计稿 → 再跑 `/verify --ui --impl`，无设计稿 → Phase 2-UI 自查 + `/verify --impl`
   - fast：仅质量地板（行为型 AC 独立证据 + `/test-run --affected`），跳过 `/verify --impl`
   - Blocker → ⛔ 回退修复，不因"未加 --review"而放行
6. **对抗式验证 Phase 1~3**（按 review_profile；产出 `int_review_state`）：
   - **audit**：inline fail-fast，必须通过（INT_REVIEWED）才允许继续
   - **fast/guarded**：⏳ 延后到 `/verify --review-drain`（风险信号触发时 guarded 可升为 inline）
   - Phase 1: 代码质量审查（/code-quality 视角）
   - Phase 2: 测试完备性审查（/testing-guide 视角）
   - Phase 2-UI: UI 质量自查（仅 🟢，ui-quality-checklist）
   - Phase 3: 综合报告，处理 Blocker
6.5. **对抗式验证 Phase 4：外部对抗审查**（按 review_profile；产出 `ext_review_state`）：
   - **audit**：inline fail-fast，必须通过（EXT_REVIEWED）才允许继续
   - **fast/guarded**：⏳ 延后到 `/verify --review-drain`

### Phase 4 外部对抗审查在 S9 中的位置

S9 阶段触发 Phase 4 时，状态字段（`ext_review_state`）、轮次控制（`max_rounds`/`--external-rounds`）、降级链（T1 codex CLI → T2 codex-mcp）、真值表与 L2 证据协议均由 [verification-flow.md](verification-flow.md) 权威定义。本文件不重复。

7. **更新自描述**：运行 /code-self-describe --update
8. **提交决策（按 review_profile 分支）**：
   - **audit**：前置门禁 `int_review_state=INT_REVIEWED` ∧ `ext_review_state=EXT_REVIEWED` 均满足才允许提交；任一为 `*_UNRESOLVED` / `*_BLOCKED` → ⛔ 阻塞提交（恢复动作见各自 canonical state 定义）
   - **fast/guarded**：独立审查（Phase 1~3+4）已延后，不等 INT/EXT_REVIEWED；质量地板 + `/verify --impl`（guarded）无 Blocker 即可提交
   - `--headless` 模式：自动提交（安全不变量已在前置步骤保证）
   - `--auto-commit` 模式：测试通过 + 无 Blocker 时自动提交
   - 交互模式：AskUserQuestion："任务 T-XX 已完成，是否提交代码？"
     - 选项："提交" / "继续修改" / "跳过"
9. **如提交**（原子提交）：
   - Commit 1: `git add [代码文件] && git commit`，信息按下方「提交信息格式」（⛔ 标题不带 keel 编号）
   - 用 `.keel/bin/keel task commit …` 登记 Commit 1 的提交
   - **audit**：状态改为 `已完成`
   - **fast/guarded**：状态改为 `review_pending`（独立审查延后），同时用 `.keel/bin/keel task set … --batch … --due … --pending-reason …` 写入
   - 以上命令见 [SKILL.md § 任务台账](../SKILL.md#任务台账流程状态的唯一载体)
   - 批末（不逐任务，见 [task-orchestration.md § 原子提交规则](task-orchestration.md#原子提交规则)）运行 /sync 并 Commit 2: `git add [文档文件] && git commit -m "docs: 更新任务状态并同步 trace"`（`shell` 拓扑的外壳仓 commit 按 [protocol.md §6.3](../../workspace-topology/references/protocol.md) 带 T-XX，其余不带）
10. **更新 TodoWrite**：将任务标记为已完成（audit）或 review_pending（fast/guarded）

## 提交信息格式

⛔ **commit 里不写任何 keel 编号与流程状态**（`shell` 外壳仓是唯一例外）——权威见 [SKILL.md §提交信息格式](../SKILL.md) 与 §任务台账。

```
<type>(<scope>): <描述可观察结果的一句话>

Why: <只写代码和 diff 表达不了的决策、约束、取舍>
Tests: <实际执行过的精确命令>
```

流程状态（`batch` / `due` / `pending_reason` / `ext_review_state` / `skip_trace_reason` / `exploration_mode` / `profile_downgrade_reason`）经 keel 命令写入任务状态（见 [SKILL.md § 任务台账](../SKILL.md#任务台账流程状态的唯一载体)），⛔ 不写 commit 尾注。

**type 类型**：以 `/commit-convention` 为权威。

## TodoWrite 集成

用户确认开始开发时：

```
使用 TodoWrite 添加任务：
- 每个任务成为一个 todo 项
- 保持定义的任务顺序
- todo 内容包含任务编号
- 提交后更新状态
```

### 批量模式下 TodoWrite

见 [task-orchestration.md § TodoWrite 集成](task-orchestration.md#todowrite-集成)（唯一权威）。
