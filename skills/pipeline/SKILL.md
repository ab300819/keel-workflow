---
name: pipeline
description: 选择并编排 keel 的初始化、为已有项目追加或迭代功能、修复、验证、收尾、外部建议、设计资产更新、暂缓任务与回扫流程。仅用于 keel 工作；已指定具体 skill 时直接使用它。
metadata:
  patterns: [pipeline, inversion]
  interaction: multi-turn
  handoff: yaml-summary-v1
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, Task
user-invocable: true
---

# keel 工作流编排器

根据用户要交付的结果选择场景，按[角色与验收](../shared/constraints.md#角色与验收)委托并衔接各阶段。场景名只用于内部路由。接受中英文提问，统一中文回复。已指定具体 skill 时直接用它。

## 选择场景

按[握手与选路规则](../shared/constraints.md#最小握手协议)确定场景后，[现场检查](#现场检查)只核实前置，缺项说明并停下，不擅自换路。

| 场景 | 原话或握手 task | 前置与委托顺序 | 摘要必含 |
|---|---|---|---|
| init | 新项目从需求做到开发交付 | [确认发布状态](#新项目) → [开始需求](#开始需求) → requirements → agent-memory → system-design（设计）→ verify（用例设计）→ system-design（拆任务）→ verify（开发就绪）→ dev-workflow → verify（运行与验收、文档对齐） | `output_files`、`new_ids.features`、`new_ids.acceptance`、各阶段 `status` |
| feature | 在已有项目追加功能，或按新规范只对齐某个 F | 已接入 keel（有 `records/meta.json` 或 00-baseline.md）→ [功能流程](references/feature-flow.md)（含开发就绪和开发；只对齐某个 F 走其[选择流程](references/feature-flow.md#选择流程)的对齐分支）→ verify（运行与验收、文档对齐） | `entry`、档位、影响面、`output_files`、`new_ids` |
| bugfix | 修复缺陷 | 定[在哪个分支修](../bugfix/SKILL.md#在哪个分支修) → [开始需求](#开始需求) → bugfix 登记、评估复杂度、诊断根因、修复、审查并了结 → 只修缺陷的分支建议收尾 | 缺陷范围、复杂度判定、修复文件、验证结果 |
| verify | 设计用例、检查质量或补跑审查 | 按[请求选择 verify 阶段](../verify/SKILL.md#选择阶段)，有问题再路由到对应 skill 修复 | 检查维度、问题摘要、建议修复 skill |
| close | 周期收尾、上线后终结需求，或放弃一个需求 | [收尾需求](#收尾需求)：准备（其中委托 sync、retrofit、agent-memory）→ `req close` → 合入；放弃的走 `req abandon` | 同步结果、沉淀文件、AGENTS.md 差异、收尾或放弃的提交 |
| insights | 吸收外部参考 | requirements（吸收外部资料）收集、用户确认并分流 → [按去向衔接](#外部建议) | 每条建议的去向、转入功能流程的需求编号 |
| design | 主动提供或更新设计稿、组件库 | 按[主动推送协议](../requirements/references/design-context.md#主动推送协议)收集并检查到达阶段 | `design_context`、目标阶段、委托目标、UI 验证提示 |
| backlog | 维护暂缓任务池 | 委托 backlog，传入 `BL` 编号（park 时为短名与摘要）与动作（park / note / reactivate / close / supersede / list）。重新激活先按[消费侧转化路径](../backlog/SKILL.md#消费侧转化路径)走目标流程，去向写好后才执行 | 条目状态迁移结果、当前清单 |
| realign | 规范升级后整仓补差距，或回扫文档健康（只对齐某个 F 走功能流程、BUG 走 bugfix） | [回扫](#回扫)已有产物，保留完成证据 | 差距数量、各阶段结果、确认项 |

### 现场检查

核对 `docs/devdocs/` 实际文件、代码提交和台账（`.keel/bin/keel task list`、`list case`）。以下只用于提出下一步建议，不覆盖明确请求。有 `docs/devdocs/state/meta.json` 时先比对它的 `branch` 和当前分支：不一致说明在子 worktree 或别的分支上，回需求 worktree 再看，这里只继续明确派给它的卡。

- 没有 keel 文档时，检查 src、lib、app 等代码目录。已有项目要接入 keel，转 retrofit 并退出 pipeline。全新项目或仅有脚手架，有需求输入时区分仅整理需求（requirements）和启动全流程（init）。
- 有文档时按下表顺序取首个适用建议。编号含义见 [devdocs 编号](../shared/devdocs-layout.md#编号与项目状态)，表里的说法见表下解释。

| 现场 | 建议 |
|---|---|
| 没有进行中的需求（没有 `state/meta.json`） | 当前分支已收尾、还没合入主分支的，先提交、合入。否则问用户做什么：新需求走功能流程，吸收外部参考走 insights 场景，补背景交 requirements（背景信息）；`.keel/bin/keel backlog list --status parked` 有暂缓项时一并列出供选，选中的按[消费侧转化路径](../backlog/SKILL.md#消费侧转化路径)走目标流程，握手 `task` 写明 BL 编号，去向写好后重新激活 |
| 没有未了结的卡 | 按[没有未了结的卡](#没有未了结的卡)的次序看 |
| 没了结的卡都是 `review_pending` | verify（清审） |
| 有待开发的卡需要放行但没放行，不论别的卡开工没有 | verify（开发就绪），范围限这些卡 |
| 其余 | 没了结的卡都只引用 BUG → bugfix；否则 dev-workflow |

- 了结：卡是已完成或已取消；BUG 是已修复或不修复。
- 必须了结的 BUG：`.keel/bin/keel list bug --status 待修复` 里，被本需求没取消的卡引用的。其余待修复的不拦收尾，怎么处理见[收尾需求](#收尾需求)。
- 实现验收过：只修缺陷的分支（由组审查把关）和没有已完成的卡的，不要 verify-report。其余要 verify-report 有「B. 实现正确性」，「摘要」的验证范围包含全部已完成的卡，没有未解决的 P1，也没过期。只覆盖一部分的不算，如多组需求里单个组审查留下的报告。
- 不需要放行：只引用 BUG 的；开发中派生的（有 `derived_from`）；来自轻量入口的，即 `description` 以「简短契约（轻量入口）：」开头。以「简短契约：」开头的是功能流程的轻量模式，照常要放行。
- 已放行：readiness-report 的「摘要」把这张卡列为放行，「问题汇总」没有涉及它的未解决 P1，也没过期。
- 过期：从报告核对的提交（verify-report 的 `verified_commit`，readiness-report「摘要」里的提交）到当前 HEAD，01～03（含分册）的手写章节，或所涉及的卡引用链上的目标、需求、AC、用例、卡的定义有实质变化；verify-report 还看代码，代码在别的仓的逐仓看，readiness-report 不看代码。改状态、登记提交、补用例的 `impl`、合进主分支带来的代码不算。过期的按没有这份报告处理。

#### 没有未了结的卡

依次看，取首个命中的：

1. 有必须了结的 BUG：用户已定不修复或以后再修的，按[缺陷记录](../bugfix/SKILL.md#缺陷记录)处置后接着往下看；其余 → bugfix（核对并了结，写明编号）。
2. 没有 01，也没有目标（`list goal`）：看 `state/meta.json` 的标题、已有的卡和待修复的 BUG（含主分支上早已登记的），判断是只修缺陷还是没写 01 的普通需求，分不清就问用户。
   - 只修缺陷：已经修好，或已定不修复、以后再修（用户说过，或引用它的卡都已取消）→ 收尾（close 场景）；还没处置 → bugfix。
   - 普通需求 → requirements。
3. 有 01 或目标，但还缺东西，补第一个缺的：没有目标或没有 01，或 `keel trace` 报「没有 REQ」「没有 AC」「确认步骤没有失败 AC」→ requirements；没有 02 → system-design（设计）；报「没有用例」→ verify（用例设计）；报「没有任务卡」→ 核对[拆任务前置](#开发前后交接)，齐备交 system-design（拆任务）。以下不算缺：
   - 引用它的卡都已取消的 AC（`list task --refs AC-N`）。
   - 引用它的卡 `description` 以「简短契约：」开头的 AC 不要求 01、02；以「简短契约（轻量入口）：」开头的，01、02 和用例都不要求。
   - 「没有填实现位置」，收尾时由 sync 补。
4. 没有一张已完成的卡 → 问用户收尾、放弃还是重新拆任务；实现验收过 → 收尾（close 场景）；否则先按报告的修复路由处理未解决的 P1，再 verify（运行与验收、文档对齐），范围写本需求全部已完成的卡。

仍有分歧时最多问三个有明确选项的问题，只问现场不能确定的事，如已有代码还是脚手架、要整理需求还是交付功能、改动是否涉及 UI。按变更规模说明档位。AGENTS.md 缺「工作流路由」可建议 agent-memory 更新，有 01 或 01、02 可建议 board 生成评审页面，均不阻塞。

### 路由播报

选定后、首次委托前先完整播报三行：

```text
路由：<场景或目标 skill>，依据：<命中的原话或 task 及现场依据>
链路：<按顺序列 skill 和阶段>
排除：<最接近的另一入口及排除理由>
```

现场检查后、返回路由建议前，按[一次性升级提示](references/realign.md#一次性升级提示阶段-3)检查产物版本。该提示不阻塞路由。若需委托只读检查，也先播报。

## 委托与衔接

流程标为委托的步骤用 Task 委托对应 skill，不代做。按[最小握手协议](../shared/constraints.md#最小握手协议)归一化档位与授权，开头调一次 workspace-topology inspect，下传 `workspace_context`。委托角色时把阶段或模式和范围写入 `task`，包括增补用例时明确写「用例设计」。整理需求时在 `task` 写「初始或增量」，由 requirements 按[选择模式](../requirements/SKILL.md#选择模式)自行分流。

只传 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 摘要、路径和新增编号。子代理自行读前置文档，pipeline 不读完整产出、检查点或大量源码。需求、设计、用例设计和拆任务只写授权的 `docs/devdocs/` Markdown 文档及规定的台账定义，retrofit 按其[阶段边界约束](../retrofit/SKILL.md#阶段边界约束最高优先级)，⛔ 实现代码交 dev-workflow 或 bugfix。状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)。子代理在摘要中交回待落账状态时，本会话用 keel 命令落账后再继续，无权时交回派你的会话。

每步核对产出文件是否存在，向用户展示不足 10 行的摘要。除[可选记忆更新](#新项目)外：

- `failed` 且有 `blockers` 时展示阻塞项，问用户修复、跳过或终止，不自行读文档排障，不跳过必需检查。
- `partial` 时展示 `blockers`、`summary.details` 待确认项和 `next_recommended`，停在当前步，由用户决定何时续做。包括开发段末 `details.milestones_pending` 非空、待用户实际验证的情况，⛔ 不继续验收和同步。
- 中断时记录剩余阶段及原因，成功才沿已授权链路继续。

### 开始需求

init、feature、bugfix、insights、design 写需求级文件或改代码之前，当前分支上要有进行中的需求（`docs/devdocs/state/meta.json` 登记的就是当前分支）。已初始化、只缺 `workspace:` 声明的，先按第 1 步补上并提交：有进行中的需求就在当前分支补；还没开始的在主分支上补，新分支上先有别的提交，`req start` 会拒绝。然后，有进行中的需求就直接继续，没有就先开始：

1. 项目还没有 `docs/devdocs/records/meta.json` 时，先在主分支上委托 [workspace-topology](../workspace-topology/SKILL.md) reconcile（它写 AGENTS.md 的 `workspace:` 块，已有声明不重复问），再执行 `.keel/bin/keel init`，一起提交。这时还没有垫片，就用 `python3 <本 skill 目录>/../shared/scripts/keel.py init`，它会写好垫片。
2. 按[需求随分支走](../shared/constraints.md#需求随分支走)第 1 步开分支、运行 `req start`、提交。

### 收尾需求

由当前会话做，只有写明委托的才派子代理。步骤和次序按[需求随分支走](../shared/constraints.md#需求随分支走)那张表。

**整个需求不做了**：直接按表里「放弃」一行做，不看验收和 BUG。原因没说的先问，看到清单后问要带回哪些。

**做完了要收尾**：按第 3～5 步。先一次问清，照用户的决定处置并提交：

- 同不同意收尾。这会删除 01～04、报告等需求级文件，之后只能从 git 历史查看。
- 没了结的卡：做完再收尾，还是转暂缓。转暂缓的先 `.keel/bin/keel backlog park --slug <短名> --note "<一句话>" --by pipeline` 拿到编号，再 `.keel/bin/keel task set T-N --status 已取消 --cancel-reason "转暂缓：<编号>"`；还没拆卡的需求条目，登记暂缓后交 requirements 删掉。
- 本分支登记（`requirement` 是当前分支）或本需求的卡引用、还是待修复的 BUG：现在修，交 bugfix；以后修，保持 `待修复`，取消引用它的卡，随合并留到主分支。⛔ 不为了收尾标成 `不修复`。

再核对前提：实现验收过，没有必须了结的 BUG（判法见[现场检查](#现场检查)），不满足的先补上。然后：

1. **准备**（第 3 步）。只修缺陷的分支不做追溯核对，其余没有内容的项跳过。
   - 合进主分支后测试失败：建一张派生的修复卡（写法同[组审查的修复卡](../dev-workflow/references/verification-flow.md#收敛)）交 dev-workflow，⛔ 本会话不直接改实现代码；已验收的代码改了，报告照常过期，要重新验收。
   - 测试通过后委托 sync 核对追溯，`task` 写「收尾核对」，刚重跑过测试的把命令、提交和结果放进 `inputs`；交回的偏差按它的修复路由处理。
   - 基线由本会话按[各章写法](../retrofit/templates/baseline-template.md)改，来源标注升为「用户确认」要用户说过；代码盘点委托 retrofit（只读盘点代码），排在代码都提交之后。新决策交 system-design（设计），握手 `task` 写「登记决策」、决策内容和依据；它交回要改的代码、守卫清单时，问用户这次落实还是延后，按[取代旧决策](../system-design/references/adr.md#取代旧决策)处理，这次落实的，拆卡、开发、验收完再接着收尾。
   - 委托 sync（沉淀经验）、agent-memory（更新），都要在 `req close` 删除需求级文件之前完成。
   - 代码仓合进它的主分支，问不问用户、由谁合同第 4 步，合完再继续。
2. **执行 `req close`**（第 4 步）。有目标的给功能日志，写给几个月后不了解这个需求的人看，⛔ 不写 F、REQ、AC、T 等需求级编号，字段规则见 `.keel/bin/keel schema log`：
   - `summary`：交付了什么，使用者能感到什么变化。
   - `modules`：改动落在哪些模块，写项目里通用的模块名。
   - `risk`：合入或上线后要留意什么，如不兼容、数据迁移、人工步骤；没有写 `null`。

   ```bash
   .keel/bin/keel req close <<'EOF'
   {"summary": "读者能把借阅记录导出为 CSV", "modules": ["loans"], "risk": null}
   EOF
   ```
3. **被拦时**按列出的原因处理，提交后重跑：缺需求条目、验收标准或任务卡的交对应 skill 补；要不要取消一张卡、怎么答一个待确认问题，问用户；里程碑没验证的，请用户实际使用，结果交 dev-workflow 登记。⛔ 不为了通过而改状态或删记录。要在交互终端执行的命令，原样交给用户跑。
4. **提交、合入**（第 5 步）。合之前问用户，用户原话已经要求合并的按 [`confirm/no-need-explicit-request`](../shared/constraints.md#不需要确认)不再问；项目要求走合并请求的，交用户合。需求分支留着，由用户决定何时删。

### 单独委托

只整理需求或补项目背景时直接交 requirements，后者写「背景信息」。只做检查时按 [verify 阶段表](../verify/SKILL.md#选择阶段)写明阶段，如补跑延后审查写「清审」。同时验代码和文档时只委托一次 verify，`task` 依序写「运行与验收」（有设计稿的 UI 任务包含界面对比）和「文档对齐」。

### 新项目

init 的 dev-workflow 按批量执行。首步只问一次「这个项目发布过吗」，不追问具体进度约定。未发布用 Sprint、阶段代号或待办池，不套语义化版本号，不混用[需求分段编号 M-N](../shared/constraints.md#m-标识登记)。已发布按语义化版本管理。通过 `inputs.release_status`（`unreleased` / `released`）交 agent-memory 写进 AGENTS.md「约定」。既有项目由 retrofit 在 00-baseline.md §2.1 处理。

requirements 首次产出 `docs/devdocs/` 后，委托 agent-memory 更新工作流路由，仅允许写 AGENTS.md、CLAUDE.md 导入行。此步可选，成功正常记录，`partial`、`failed` 或 `interrupted` 保留原状态和阻塞项，提示后继续。

### 开发前后交接

新增功能进入开发前，本次范围内的行为型 AC 都要有用例，还要有任务卡和 verify（开发就绪）通过证据。轻量模式由功能流程直接写入最小条目也算，可以没有 02，仍须委托 verify。缺陷由 bugfix 自行判定复杂度并决定是否调 system-design（拆任务）→ dev-workflow，pipeline 不绕过它。

| 来源 → 去向 | 必传证据与停止条件 |
|---|---|
| verify（用例设计）→ system-design（拆任务） | 新增用例编号及其覆盖的验收标准（AC）；本次范围内没有行为型 AC 时编号可以为空，写明原因。须有 01、02，且 `keel trace` 对范围内的 AC 不报「没有用例」，否则停下指出缺项 |
| system-design（拆任务）→ verify（开发就绪） | 新增任务编号，`keel trace` 没有「没有任务卡」。按[开发就绪检查](../verify/references/consistency.md#开发就绪)展示阻塞问题，修复后重试 |
| verify（开发就绪）→ dev-workflow | 通过状态、阻塞级问题（P1）清零证据、可执行的任务范围，缺放行证据不得开工 |
| dev-workflow → verify（运行与验收、文档对齐） | 完成任务、修改文件、测试结果、补过的用例实现位置。dev-workflow 每次调用已收尾（后置测试、同步；批量另做沉淀），后置 verify 只做验收与文档对齐 |

功能档位按[功能流程判定表](references/feature-flow.md#自动模式检测三档)判定（含依据不足时的处理）。深度档的独立审查按[深度模式](references/full-mode-steps.md)执行。完成后展示影响面摘要。

### 外部建议

requirements 按[去向](../requirements/references/external-insights.md#去向)分流后交回摘要，本会话按[记录顺序](../requirements/references/external-insights.md#记录顺序)收口：`handoffs` 委托对应 skill，里面的缺陷一律只登记，要马上修的登记后另走 bugfix 场景（不属于当前需求的不在这里登记，直接走）；`backlog_pending` 用 keel 命令落账；`requirements_pending` 等需求开始后再委托 requirements 写入，`task` 写明已经用户确认。没有现在就做的需求时到此结束，不用开分支。

现在就做的需求写好后，按[下一步](../requirements/references/external-insights.md#下一步)接功能流程。

### 设计资产

pipeline 只收集和委托，不写设计文档，不中断开发。按[到达阶段](../requirements/references/design-context.md#阶段检测与路由)处理，委托 requirements 时写「设计资产更新」，委托 system-design 时写「拆任务，补设计稿引用」，提示核对 UI 时指明 verify（运行与验收）。

### 回扫

默认按[规范回扫](references/realign.md)比对 `spec_version`（产物模板版本），必要时先做[台账迁移](references/realign.md#台账迁移)，再依次处理主链路和旁路。可限定路径或只预览差距，预览不改业务产物。无法提问时必须显式指定回扫或拒绝升级，不隐式执行。

用户要求检查文档健康时按[健康回扫](references/realign-scope-health.md)执行，默认只出报告，可限定路径、规则或变更范围。

## 子 Agent 摘要格式

当本 Skill 作为子 Agent 运行时，返回 yaml-summary-v1；完整 envelope 见 [../shared/constraints.md](../shared/constraints.md) § 2。pipeline 私有字段只放在 `summary.details`：

```yaml
summary:
  headline: "init 已完成需求、记忆更新和设计"
  details:
    entry: init | feature | bugfix | verify | close | insights | design | backlog | realign
    feature_mode: 轻量 | 完整 | 深度
    stages_completed:
      - { skill: requirements, status: success }
      - { skill: agent-memory, status: success }
      - { skill: system-design（设计）, status: success }
    stages_remaining:
      - verify（用例设计）
      - system-design（拆任务）
      - verify（开发就绪）
      - dev-workflow
      - verify（运行与验收、文档对齐）
    interrupt_reason: "用户选择退出"  # 仅中断时
```

| 字段 | 含义 |
|------|------|
| `entry` | 本次入口，必须对应内部场景之一 |
| `feature_mode` | 走功能流程时（含外部建议转入的），取 [功能模式判定](references/feature-flow.md#自动模式检测三档)；bugfix 场景改交复杂度（简单 / 复杂） |
| `stages_completed` | 只记被委托的 skill 及其 status；含 dev-workflow 条目（不论 status）即表示已触发开发；pipeline 自己执行的轻量步骤不记。例：Step 5 用户不开发 → `[{skill: verify（开发就绪）, status: success}]`；Step 5 返回 partial → 末项 `{skill: dev-workflow, status: partial}` |
| `stages_remaining` | 用户中断或 partial 时的剩余阶段 |
| `interrupt_reason` | 仅中断时记录用户选择或环境限制 |

`output_files`、`new_ids`、`next_recommended` 仍使用共享 envelope 字段；pipeline 只填文件路径、新增编号和下一建议 skill，不扩展字段语义。

## 下一步

实现验收通过后建议收尾。收尾后可继续新增功能、修复缺陷，或请 agent-memory 读取上下文交接给新会话。
