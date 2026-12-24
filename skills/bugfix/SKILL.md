---
name: bugfix
description: 修复 keel 项目的缺陷并维护回归证据。非 keel 项目修复用 dev-flow。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, Task
metadata:
  patterns: [inversion, pipeline]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# Bug 修复

测试先行的 Bug 修复流程，确保每个修复都有回归测试保护和完整记录。

## 选择流程

按[握手与选路规则](../shared/constraints.md#最小握手协议)先报选择与依据，现场只查前置，缺项说明并停下。

| 原话或 task | 执行 |
|---|---|
| 修复报错、崩溃、Issue 或测试失败 | 从 Step 1 收集信息并评估复杂度 |
| 只登记，以后再修（含外部建议交来只登记的） | 按[缺陷记录](#缺陷记录)查重后 `add bug`，交回编号就结束。不开分支、不建卡、不诊断 |
| 核对并了结：引用它的卡都了结了，或放弃需求时带回、修复其实已进主分支，BUG 还是 `待修复` | 不重新诊断、不建卡。核对引用它的没取消的卡都已完成并审过（放弃需求时带回的没有卡，改为核对 `req abandon` 输出里它原来的修复提交都在主分支上），`root_cause` 和 `regression` 已填，并按 `regression` 写的方式复核通过（自动测试、验证命令、人工核对都算），再从[缺陷记录](#缺陷记录)「审过」那一行接着做，然后 Step 6。证据不全才回到对应步骤：根因没查明回[根因诊断门](#根因诊断门原因不明时必过)，`regression` 空着或复核不过回 Step 3，没审过回 Step 5 |
| 规范升级后只对齐已修复的某个缺陷 | 按[回扫契约](../pipeline/references/realign.md)读缺陷记录，核对 `regression` 的测试和 `fix_commits` 的提交还在。引用它的卡（`list task --refs <缺陷编号>`）还在的，委托 dev-workflow，握手 task 写「回扫开发 T-N」补差距；卡已随收尾删掉的只报告结果。不重新修复 |

新功能交 pipeline（功能流程），本次不处理的改进入暂缓池。支持中英文提问，统一中文回复。开头沿用上层 `workspace_context`，缺失时调一次 workspace-topology inspect。按[最小握手协议](../shared/constraints.md#最小握手协议)归一化档位与授权并下传。状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)，无权时交回派你的会话。入暂缓池用 `.keel/bin/keel backlog park --slug <短名> --note "<一句话>" --by bugfix`；受托时把短名与一句话写进 `summary.details` 交回，由有权会话执行。

## 工作流程

先[定在哪个分支修](#在哪个分支修)，再定位并确认根因，评估复杂度。简单缺陷由本会话登记缺陷、建一张卡，走完 Step 3–6；复杂缺陷按[复杂修复](#复杂修复)委托。两路都要先用失败测试证明缺陷存在，再修复、审查、了结。

### 在哪个分支修

- 缺陷属于某个进行中的需求 → 直接在那个需求的分支上修。
- 其余 → 从主分支开一条分支，按 [`req/lifecycle`](../shared/constraints.md#需求随分支走) 开始一个只修缺陷的需求；当前检出里有别的需求，或同一批马上要开始一个，就另开 [worktree](../shared/constraints.md#并行工作区git-worktree)。**不写 01–03**，修完按 [pipeline § 收尾需求](../pipeline/SKILL.md#收尾需求)收尾合入。存量代码没有 F、REQ、AC，⛔ 不为它编一条。

## 根因诊断门（原因不明时必过）

单文件缺陷也须先查明原因，诊断本身无需拆任务。

1. **复现基线**:固定稳定复现条件(输入、环境、步骤);无法稳定复现 → 先解决复现,不进入假设。
2. **假设清单**:列出候选根因,每条写明"若成立,应观察到什么"。环境若提供跨会话历史检索(如 `/mem-search`),可查同症状此前是否修过(查询带上函数名、模块名等代码标识符,纯症状词常查不到);⛔ 历史命中不替代步骤 3-4 的证实。
3. **验证**:逐条证实或证伪假设,**只为证伪或证实,不顺手改逻辑**。
4. **证伪确认**:假设被证实 → 根因成立,进入失败测试(测试断言应指向该根因);被证伪 → 划掉,取下一条;一轮清单耗尽为一轮。

⛔ 根因未经证实不得修复。连续两轮假设全部证伪时必须停下，说明已排除哪些，向用户要新线索：有就继续诊断，没有就登记缺陷后先暂停。证实后若发现跨模块，回到复杂度评估。

## 缺陷记录

缺陷的登记、根因、回归、了结只在这里规定，组审查开出的[只引用 BUG 的修复卡](../dev-workflow/references/verification-flow.md#收敛)也照做。记录是项目级的，长期留在主分支，本身就是修复日志；字段见 `keel schema bug`。命令均为 `.keel/bin/keel …`。

| 时机 | 做什么 |
|---|---|
| 建卡前 | 先看 `list bug --status 待修复`，已经登记过的沿用；没有才 `add bug`。再看 `list task --refs <缺陷编号>`，有没了结的卡就从它现在的状态接着做，没有才建；卡的 `refs` 写缺陷编号 |
| 根因证实、回归测试写好后，卡转 `review_pending` 之前 | `set <缺陷编号>` 填 `root_cause`（技术层面为什么会出错）和 `regression`（回归测试的位置；没有可测行为的，写验证命令或人工核对方式），审查要对照它们 |
| 审过，引用它的没取消的卡都转 `已完成` 后 | `set <缺陷编号>` 把 `status` 改为 `已修复`。`fix_commits` 由工具跟着卡上登记的提交填，含测试提交 |
| 确认不修 | 用户同意后把 `status` 改为 `不修复`，查明的原因照填 `root_cause`，为什么不修写进提交信息；已建的卡取消 |
| 以后再修 | 用户同意后保持 `待修复`，已建的卡取消；它不拦[收尾](../pipeline/SKILL.md#收尾需求) |

```bash
.keel/bin/keel add bug <<'EOF'
{"slug": "login-timeout", "title": "登录超时后不跳回登录页", "severity": "P1", "found_by": "用户反馈"}
EOF
.keel/bin/keel task add <<'EOF'
{"title": "修复登录超时不跳转", "description": "过期时跳回登录页。复现：登录后把系统时间调快 2 小时再点任意菜单，页面停在空白", "refs": ["<缺陷编号>"]}
EOF
.keel/bin/keel set <缺陷编号> <<<'{"root_cause": "过期判断用了本地时钟", "regression": "tests/test_auth.py::test_expired_session_redirects"}'
.keel/bin/keel set <缺陷编号> <<<'{"status": "已修复"}'
```

- `severity`：按顺序取第一个符合的。P0：数据损坏、金额等关键结果算错、安全问题（不论影响多少人），或核心功能不可用且没有替代办法。P1：其余影响主要功能的。P2：剩下的。区别于[验收问题分级](../verify/references/p-severity-rubric.md)。
- **缺陷卡的验收依据**：只引用 BUG 的卡没有 AC，拆卡自查、写测试、组审查和验收都对照卡 `description` 里的复现条件与预期、记录里的 `root_cause` 和 `regression`，并实际跑一遍回归测试。⛔ 不为它编 AC。
- 复现条件、预期与实际写进卡的 `description`；怎么修的看提交，外部 Issue 号写进提交信息。缺陷记录里不写 AC、T 等需求级编号，它们收尾后就不存在。
- 能让别处少踩坑的教训，按 [sync 沉淀经验](../sync/SKILL.md)写进 `patterns/`，不写进缺陷记录。

## Step 1: 理解 Bug

收集 Bug 信息：

| 信息 | 来源 | 必要性 |
|------|------|--------|
| Bug 描述 | 用户输入 | **必须** |
| 复现步骤 | 用户输入 | 建议 |
| 预期行为 | 用户输入 | 建议 |
| 实际行为 | 用户输入 | **必须** |
| 发现来源 | 手动测试 / 用户反馈 / 自动测试 | **必须** |
| 违反的 AC | 缺陷属于进行中的需求时，看它违反哪条；说不清或存量代码不填 | 可选 |
| Issue 编号 | 用户输入 | 可选 |

如信息不足，使用 AskUserQuestion 询问。

### 复杂度评估

核对受影响的模块、文件及调用方，说明是否波及其他功能、是否需要多步修复。不涉及多个模块、也不需拆分步骤时走简单流程。涉及多个模块或需拆分步骤时，说明命中项与依据，请用户确认[复杂修复](#复杂修复)（推荐）。⛔ 仅当用户明确选择「继续简单流程」才可跳过拆分。

## Step 2: 定位代码

原因不明先过[根因诊断门](#根因诊断门原因不明时必过)。向用户确认定位结果，再登记缺陷、建卡（见[缺陷记录](#缺陷记录)）。简单缺陷只建一张，[审查档位](../system-design/references/task-breakdown.md#分层与步骤)按那里的信号选；说得清违反哪条 AC 的，`refs` 连同那条 AC 一起写。

## Step 3: 编写失败测试

Step 3–4 就是做这一张卡：按[单卡流程](../shared/card-flow.md)做，插槽取值照 [dev-workflow § 做一张卡](../dev-workflow/SKILL.md#做一张卡)，本节只写缺陷特有的部分。验收依据是复现条件与已证实的根因，失败测试就是缺陷复现。测试命令按 verify [运行测试](../verify/references/run-and-accept.md#运行测试)确定。

## Step 4: 修复代码

### 修复原则

- [ ] **最小改动**：只修改必要的代码
- [ ] **不引入新功能**：修复 Bug，不顺便重构
- [ ] **遵循现有风格**：与周围代码保持一致

## Step 5: 审查与了结

卡转 `review_pending` 后按 [dev-workflow § 组审查](../dev-workflow/references/verification-flow.md#组审查)审。通过后卡转 `已完成`，再按[缺陷记录](#缺陷记录)了结。

卡引用了 AC、所属目标还有卡没做完时，现在审不了：提交好文档，卡停在 `review_pending`，告诉用户在等哪些卡（`.keel/bin/keel task groups`），回到原需求接着做。组齐审过后，按[选择流程](#选择流程)的「核对并了结」收尾。

## Step 6: 提交文档

代码在做卡时已经提交。`docs/devdocs/` 下的改动另提交一次：缺陷记录、卡、`audit/` 里的注错记录和审查材料，以及工具更新的生成文件。测试未通过不得提交；没有自动提交授权时先问用户。代码不在本仓时（`workspace_context.mode` 不是 `inline`），代码提交进各代码仓，这些提交进文档仓，见 [N+1 仓提交协议](../workspace-topology/references/protocol.md#6-n1-仓提交协议)。格式按 [commit/style](../shared/constraints.md#提交信息)，编号约束见 [card-flow § 零 keel 编号](../shared/card-flow.md#零-keel-编号)。

## 复杂修复

按[角色与验收](../shared/constraints.md#角色与验收)分工。以下步骤按[委托规则](../shared/constraints.md#委托边界)委托，握手 `task` 每次写明一个阶段或模式和范围。登记缺陷由本会话做，填记录、了结、同步和提交文档由 dev-workflow 做。

1. 核对前置。缺陷违反进行中需求的 AC 时，按[拆任务前置](../system-design/SKILL.md#选择阶段)核对，缺 01 或 02 停下请授权，获准后按需委托 requirements（初始或增量）、system-design（设计）；AC 没有用例时委托 verify，`task` 写明「用例设计」和本缺陷范围。存量代码的缺陷没有这些前置，⛔ 不为它补 01–03。
2. 必须委托 system-design（拆任务），`task` 写明缺陷编号、根因、定位证据和回归测试要覆盖的场景，每张卡的 `refs` 写缺陷编号。未取得卡不得进入开发。
3. 根因证实后委托 dev-workflow 执行这些任务。每个子任务独立修复和测试，最后集成验证，交回测试结果和[完成门证明](../shared/constraints.md#完成门工具检查)。返回后本会话只核对[缺陷记录](#缺陷记录)已了结、文档已提交，缺什么补什么。

派出去做时，被委托方自行读文档，只传 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 摘要，不传全文，不由编排层读完整产出排障。未成功停在当前步，`failed` 时展示 `blockers` 询问用户。dev-workflow 返回 `partial` 时，bugfix 也返回 `partial`，原样上传 `summary.details.milestones_pending` 和 `next_recommended`，等待用户验证。

## 约束

### 追溯同步约束

- [ ] 简单缺陷修完后由本会话执行 `/sync`，哪些分支不做见 [dev-workflow 收尾](../dev-workflow/SKILL.md#一次调用)
- [ ] 回归测试只记在缺陷记录的 `regression`，不登记进 03。暴露需求缺口交 requirements（初始或增量）

### 测试约束

- [ ] 测试代码禁止弱断言（参考[测试规范](../standards/references/testing.md)）

## 子 Agent 摘要格式

受托时按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回，`skill: bugfix`，`new_ids` 记缺陷与卡的编号；只修缺陷的分支，了结后下一步建议收尾，其余回到该需求原来的下一步。`summary.details` 私有字段：`bug_id`、`complexity`（simple / complex）、`regression`（回归测试位置）、`fix_commits`、`milestones_pending`（仅复杂 Bug 路径的 dev-workflow 返回 partial 时原样透传，此时本信封 status 也为 partial）。

## 特殊情况

### Bug 无法复现

失败测试直接通过，说明没有复现。核对复现条件是否完整、环境有没有差异、最近的提交是不是已经修了它，再与报告者确认。

### Bug 暴露设计缺陷

如 Bug 暴露了设计问题：

```
1. 先用最小改动修复当前 Bug
2. 本次不处理的改进入暂缓池；日后重新激活时再用 /refactor 做系统性改进
```
