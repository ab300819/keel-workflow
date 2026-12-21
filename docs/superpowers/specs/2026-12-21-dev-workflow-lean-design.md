# dev-workflow 精简：一卡一上下文 + 按 F 集中审查（设计稿）

> 状态：待用户审阅。方向由用户 2026-12-21 定，三方独立调研（Claude 子代理 / codex / agy）对齐后成稿。
> 分支：`refactor/dev-flow-opt`（基于 main 299338b；B.6 断链修复已提交 63f1e02）。
> 关联：[精简执行路径](2026-11-22-keel-executor-lean-path-design.md)（执行者模式、完成门；本稿把它的做卡流程推广到主会话）。

## 1. 为什么做

### 1.1 用户原话（逐字）

> 我需要你全面审视 dev-workflow 流程，基于以下几点：
> 1. 简化流程，尤其会干扰大模型推理的表述，更多只做流程指引
> 2. 节省token，避免无用的上下文传递
> 3. 加速，双子agent 太慢，而且子代理在这种场景下合适吗？
> 4. 开发质量仍然要保证，TDD 仍然需要

> "自审"有必要每个commit审一次吗？此处会有大问题，往往只审了局部细节，而非全局最优，而且可能出现无法收敛情况；verify 是哪一步，我更倾向集中审查，按 F 进行

> 现在一张卡最起码审5次，非常浪费且没必要；而且外审写死了codex，应该是异种模型

用户逐项定：契约去掉（有 01/02/03 时不写）；自审整个删掉，连带改 constraints；按 F 集中审查；加上「F 首卡先打通端到端」的拆任务规则。

### 1.2 现状问题（三方一致，已核对原文）

| 问题 | 依据 |
|---|---|
| 一张卡串行起 Test Agent、Impl Agent，guarded/audit 再加 verify、Phase 1~3 自审、最多 3 轮外审，批末清审再逐卡补跑一遍。50 张卡的审计里子代理占 47% token，派单与等待占 37% | SKILL.md:96-108、:172-184；task-orchestration.md:532-649；精简执行路径 §1 |
| 信息屏障挡不住「实现迁就测试」：实现方要跑测试，看得到测试代码 | 精简执行路径 §1 |
| 主会话流程从不产生测试提交，donegate 在没有 `kind=test` 登记时直接放行，顺序、冻结、注错三项检查在主会话从未触发 | donegate.py:143-146；execution-flow.md:190-191 |
| 架构写了三个互相矛盾的版本 | SKILL.md:85（任务子代理全包）、:172（双子代理）、auto-mode.md:67-75（每任务一个子代理） |
| 审查单位是卡，只看得到切片：看不到全局结构，改一张卡又冒出相邻卡的问题，不收敛（外审因此设了 3 轮上限） | verification-flow.md:307-346 |
| 外审写死 codex（CLI → codex-mcp）；宿主就是 codex 时等于自审 | verification-flow.md:297-346；external-reviewer-integration.md:36「embedded-headless 仍只用 codex，⛔ 不调 agy」 |
| SKILL.md 正文 33.7KB，超 24KB 上限，agy 从第 297 行起读不到 | health-lint `skill/size-cap` |
| 大量规格在替模型推理或复述工具已保证的规则：信息屏障、测试不可变、修复安全网、13 个步骤标记 + 17 行续做表、强制程度矩阵、AC 类型×证据矩阵、计数阈值传播闸 | 见 §6 删改清单 |

## 2. 目标、非目标、反目标

**目标**

- G1 一张卡只在一个上下文里做完：同一执行者先写测试再写实现，不拆子代理。
- G2 TDD 由工具保证：测试先提交（Commit T）、冻结、注错有记录、行为卡必须有测试提交，全部由完成门检查。
- G3 每张卡不做审查，只过机器门；审查按 F 集中做一次，由 verify 验实现 + 异种模型外审各一次。
- G4 外审选与宿主不同家的模型，不写死 codex。
- G5 规格只做流程指引：一条规则只写一处，删掉工具已保证的复述与替模型推理的条文；SKILL.md 正文 ≤ 24000 字节。

**非目标**

- 不改 verify、sync、compound 的内部做法，只改它们被调用的时机与范围。
- 不做 Phase 4 状态机脚本化（三方中两方提议，属新增工具，另立）。
- 不做红/绿验退出码的工具取证（同上，另立）。
- dev-flow（非 keel）的批量逐项审查不改：非 keel 项目没有 F。

**反目标**

- 删审查后质量下降：机器门少一条都不行；F 审查漏掉某张卡的改动。
- 新增用户要记的参数。
- 留下「视情况」「建议」类流程裁量。

## 3. 方案比较

| 方案 | 做法 | 取舍 |
|---|---|---|
| A. 保留双子代理，只修剪 | 契约并入 Test Agent、阻塞等待、补 Commit T | 只省协调回合，子代理重读上下文的成本不动；信息屏障本来无效 |
| B. 全部在当前会话直跑 | 单卡、批量都不派子代理，靠换会话控上下文 | 最省；headless 长批次无法换会话，主线上下文线性膨胀 |
| **C. 一卡一上下文（采用）** | 单卡在当前会话做；主会话多于 1 张卡时每卡派 1 个子代理做整卡；审查按 F 集中 | 去掉卡内重读与串行等待，保住批量时主线上下文；代价是失去名义上的信息屏障，由 Commit T 顺序、冻结、注错、F 审查兜底 |

审查方式另比较过「逐卡审（现状）」与「按 F 集中审（采用）」：逐卡审发现得早但看不到全局、不收敛；按 F 审把跨卡集成问题放到 F 收尾，局部缺陷由逐卡机器门当场拦，结构问题由写代码前的设计确认拦（system-design/SKILL.md:54-58），再加 §4.5 的首卡端到端让集成问题提早暴露。

## 4. 设计

### 4.0 审查组（本稿的核心概念，只用已有字段）

- 拆任务规则：**每张卡最多关联一个 F**；跨 F 的工作拆成多张卡（system-design，§4.5）。
- 每张卡属于且只属于一个**审查组**，记在台账已有字段 `batch`：有 F 的卡组名为该 F 编号；没有 F 的卡（基础设施、约束、inline 无 F）以自己的任务编号为组名。
- 写入：system-design 拆任务时 `task add --batch F-xxx`；无 F 的卡不传 `--batch`，由工具默认取刚分配的编号（keel.py `task add` 增加 `--batch`，缺省 = 新编号）。inline 入口物化 stub 时同样处理。
- 选这个做法的理由：多 F 归属、F 是否齐卡、部分审查的覆盖范围，都随「一卡最多一 F + 一卡一组 + 已有字段」消失，不新增台账字段。

### 4.1 做一张卡（主会话与被派执行者共用，唯一来源写在 SKILL.md）

1. 读卡与关联 AC、03 用例、相关代码；失效卡（`superseded_by`）立即停；依赖未就绪停。
2. **写测试**：断言来自 01 的 AC 与 03 的用例编号。行为卡在旧代码上应失败；`move` 卡与表征测试应全绿。不写 Sprint Contract；只有 inline 轻量入口（无 01/02/03）时先写一份简短契约作测试依据。
3. **Commit T**：只含测试文件和让测试能编译的接口骨架。复用已冻结的测试集时不产生新 Commit T，登记被复用的那个测试提交。
4. **写实现、重构**：跑到绿，`skipped/todo = 0`。怀疑测试本身有错 → 停下问用户，⛔ 不改测试。
5. **注错一次**：在实现里临时引入一处错误，确认至少一条本卡测试变红，还原并复绿；记下位置与变红的测试名。复用已注错的测试集时不重复。（Commit T 时实现不存在，测试本来就红，此时注错证明不了检错能力。）
6. **取证**：逐条本卡 AC 给可定位证据；声称与实际 diff 对照；跑受影响测试（规则按 verify [运行测试](../../../skills/verify/references/run-and-accept.md#运行测试)）。
7. **Commit 1**（代码）。

**登记**（只由驱动 dev-workflow 的会话做，台账写权按 `ledger/state-writers`；被派执行者跳过本段，把 sha、测试结果、注错记录随交卡消息交回）：

```bash
.keel/bin/keel task set <id> --status 进行中                        # 开工
.keel/bin/keel task commit <id> <repo>@<Commit T sha> --kind test --note "<一句话>"
.keel/bin/keel task commit <id> <repo>@<Commit 1 sha> --note "<一句话>"
# 注错记录写 audit/<id>/
.keel/bin/keel task set <id> --record audit/<id>/ --status review_pending \
    --due <sprint:ID|YYYY-MM-DD> --pending-reason deferred-<档>       # move 卡改为 --status 已完成
```

（`batch` 已在建卡时写入；完成门在 `task set --status` 时检查。施工时以 keel.py 实际参数为准逐条核对。）

**断点续做**：看 git 与台账——无 Commit T → 从写测试开始；有 Commit T 无 Commit 1 → 从写实现开始；两者都有 → 从取证开始。删掉 S1~S12 步骤标记、续做信号表与 Step 1.5 五项证据复核（已完成以完成门为准）。

**子代理只用于**：主会话一次调用多于 1 张卡时每卡 1 个（按上面流程做整卡，交回交卡字段）；读大输出（全量测试、大日志，只回失败摘要和退出码）；独立审查（§4.3）。⛔ 不为契约、测试、实现、单卡验收单开子代理。

### 4.2 一次调用的流程（单卡与批量同一套）

1. 解析指定符、拓扑排序、里程碑分段（照旧）。批量时批初跑一次测试基线（删每卡开工前基线）。
2. 逐卡做 §4.1：单卡在当前会话做；多于 1 张卡时每卡派 1 个子代理。编排器收交卡、登记、过完成门。
3. 某审查组的卡全部提交（`task list --fields id,status,batch` 中该组无 `待开发` / `进行中`）→ 立即做该组审查（§4.3）。
4. 段末人工验证停点照旧（在该段各组审完之后）。
5. **收尾，每次调用都做**：受影响测试（单卡）或全量测试加追溯（批量）、`/sync`、Commit 2（含 shell 拓扑的指针更新，照旧 N+1 仓协议）；批量另做 `/compound`。自描述移到这里做一次。

### 4.3 按组集中审查（取代逐卡 verify、Phase 1~4 与逐卡清审）

- **触发**：§4.2 第 3 步。用户经 verify（清审）发起时走同一套（保留清审作为用户入口，pipeline 的路由不变）。
- **审查材料**：`keel task diff <组>`（新增）按仓列出组内各卡登记的提交（不含 integration），逐个 `git show` 去重后写入一个文件。⛔ 不用 `--diff-range` 的连续区间（会混入夹在中间的别组提交）。材料文件同时供 agy 读取（agy 命令行模式不能执行 git）。
- **对照依据**：F 组按该 F 的 AC、02 设计、03 用例，并在当前代码上跑该 F 的验收测试；无 F 的组按卡关联的约束（CON / 制品型条件），inline 卡按其简短契约。
- **谁审**：
  1. verify（运行与验收，验实现；UI 卡有设计稿时同一次调用里一并做 UI 对齐）。
  2. 异种模型外审（§4.6），先看全局：结构、跨卡一致性、是否达成 F 目标，再看细节。组内只有 fast 卡时不做外审，`ext_review_state` 留空（现有三个取值都表示发起过外审）。（我的判断：给档位留一个省成本的作用，见 §4.4）
- **收敛规则**：只认组内、本 F 范围的问题；范围外发现 `backlog park`。Blocker 开修复卡（`--derived-from`，`batch` 同组），按 §4.1 做；复审看修复卡的改动，并重跑原来失败的 F 验收场景；第二轮仍有 Blocker → 停下交用户，⛔ 不自动循环。
- **结果**：通过 → 组内卡一起转 `已完成`，做了外审的写 `ext_review_state`；未过 → 保持 `review_pending`。
- **删除**：Phase 1~3 同进程角色自审、`INT_*` 状态、逐卡 inline verify、逐卡 inline 外审、外审 3 轮上限、逐卡清审、计数式风险传播闸。

### 4.4 档位的新含义

review_profile 不再决定「何时审」（统一在组收尾），只决定审查深度：

| 档 | 组审查 |
|---|---|
| fast | 组内全是 fast：只做 verify |
| guarded / audit | 组内有任一张：verify + 异种模型外审 |
| move | 不进组审查；完成门判纯移动后直接 `已完成`；判定不过升 guarded（照旧） |

不设「audit 卡审完才能开工下游」的门：同一组内首卡常是 audit（依赖链根节点），下游卡又在同组，会与「组齐才审」互相等待。（codex 审查第 1 条）

### 4.5 拆任务规则（system-design）

task-breakdown.md：
- §追溯与设计稿：「每卡直接关联 F」改为「每卡最多关联一个 F，跨 F 的工作拆卡」。
- §粒度与依赖加一条：每个 F 的第一张卡（依赖最前）打通一条最薄的端到端路径（入口到存储或输出），其余卡在它之上加宽；F 没有端到端路径（纯库、纯配置）时不适用并在卡上注明。
- §写入与增量更新：`task add` 增加 `--batch <审查组>`，规则见 dev-workflow §审查组。
- UI 卡模板（task-template.md:174）「先实现再补测试」改为测试先行（或按 §4.7 登记免测理由）。

### 4.6 外审选异种模型（adversarial-review）

- 规则只写一处（external-reviewer-integration.md）：外审方的**实际模型族**必须与宿主不同（沿用 :502 按模型族选 agy 模型的规则）；可用性按现有冒烟检测。
- 去掉「embedded-headless 只用 codex、⛔ 不调 agy」（external-reviewer-integration.md:36、adversarial-review/SKILL.md:379），改为引用上条。
- 编排器把 §4.3 的审查材料文件交给外审方（agy 用 `--add-dir`）。
- 都不可用 → `EXT_BLOCKED`，⛔ 不退回同模型审查（照旧）。
- dev-workflow 只写「外审按 adversarial-review 选异种模型」。

### 4.7 工具改动（keellib + keel.py，需协调：归并行化会话）

| 改动 | 说明 |
|---|---|
| 行为卡必须有测试提交 | 完成门：卡没有 `kind=test` 登记、也没有登记 `test_exempt_reason`、且不是 `move` / 探索模式 → 拒绝 `已完成` / `review_pending`。有 `kind=test` 时还要求至少一个代码提交。新字段 `test_exempt_reason`（`task set --test-exempt-reason "<原因>"`，与 `skip_trace_reason` 同形），用于无可测行为的制品卡；不再按 `layer` 猜。（codex 审查第 5、6 条） |
| `task add --batch` | keel.py 增加参数；缺省 = 新分配的编号 |
| `task diff <组>` | 输出组内登记提交的 `git show` 去重合集到文件 |
| `pending_reason` | 增加 `deferred-audit` |

工具只保证：顺序、冻结、行为卡有测试提交或有登记的免测理由、组内提交齐全。Commit T 是否「只含测试与骨架」、注错是否真做，归组审查核对，规格里不宣称由工具保证。

### 4.8 规格瘦身后的结构

- **SKILL.md**（目标 ≤ 20KB）：触发与入口、失效门、§4.0 审查组、§4.1 做卡流程与登记、§4.2 调用流程、§4.3 审查（指针到 verification-flow）、停点与问用户的时机、摘要字段。删：frontmatter 版本说明（:10-25，历史归 git）、维护者规则（:36-42）、模式选择表、双 Agent 图与约束、调度表、模型分档、Skill 协作表、质量地板复述、对抗式验证节、依赖/断点/自动提交约束清单、提交信息格式复述（归 commit-convention，只留「不写 keel 编号」一句与链接）、历史理由段。
- **execution-flow.md**：删除。表征测试先绿规则移到 SKILL.md §4.1 第 2 步，refactor/references/rewrite-flow.md:61 改链过去。
- **task-orchestration.md**：留指定符解析、拓扑排序、里程碑分段与段末停点、检查点、批量报告；删 Test/Impl 协议（:532-649）、续做状态机与信号表、传播闸、Step 1.5。
- **verification-flow.md**：改写为「组审查」：触发、材料、收敛、状态、move 判定、post-commit 恢复；删 Phase 1~3、INT、示范报告、AC 类型×证据矩阵（原则在 constraints 义务按档计算）、修复安全网、Phase 4 通道细节（指向 adversarial-review）。保留 `### 集中清审` 锚点（verify/SKILL.md:28 引用）。
- **auto-mode.md**：架构只引用 §4.2；决策表只列确认点在 headless 下怎么处理；删与 SKILL.md 重复的安全不变量与重试伪代码。
- **executor-mode.md**（需协调）：步骤改为引用 SKILL.md §做一张卡；只留执行者差异：判定、不写台账和 `audit/`、交卡字段（sha、测试结果与退出码、注错记录；删 Sprint Contract 与逐卡审查结论字段）。
- **skeleton-examples.md、ui-quality-checklist.md、inline-entry.md、realign.md、CLAUDE.md**：对齐新流程（删 test.skip 微步骤；inline 入口保留简短契约并写 `batch`；realign 加本次变更条目；CLAUDE.md 重写）。

## 5. 跨 skill 改动清单

| 文件 | 改动 | 归属 |
|---|---|---|
| skills/dev-workflow/** | §4.0–4.4、§4.8 | 本会话 |
| skills/dev-workflow/references/executor-mode.md | §4.8 | 需协调（并行化） |
| skills/shared/constraints.md | review_profile 四档表改为 §4.4；质量地板第 2 条改「Commit T 后冻结」；review_pending 含义（audit 也进入、`batch` = 审查组）；删 `int_review_state` 行与 INT 相关文字；完成门节加「行为卡须有测试提交或免测理由」；升 spec_version | 本会话（共享层） |
| skills/shared/scripts/keel.py、keellib/{donegate,schema,tasks}.py + tests | §4.7 | 需协调（并行化） |
| skills/verify/SKILL.md、references/run-and-accept.md | 清审改为调用 dev-workflow 的组审查（同一套）；验实现支持一次含 UI 对齐 | 本会话，通知角色梳理 |
| skills/adversarial-review/SKILL.md、references/external-reviewer-integration.md、cross-validation.md | §4.6 | 本会话 |
| skills/system-design/references/task-breakdown.md、templates/task-template.md | §4.5 | 本会话，通知角色梳理 |
| skills/refactor/references/rewrite-flow.md:61 | 表征测试链接改指 SKILL.md | 本会话 |
| skills/system-design/templates/design-template.md:106、references/design-boundary-guide.md:19、skills/verify/references/realign.md:67 | 「Test Agent」改为「写测试的执行者」 | 本会话 |
| README.md:139、docs/architecture.md | 描述对齐 | 本会话 |

dev-flow（非 keel）不改：用户只点名 dev-workflow。（codex 审查第 13 条）

## 6. 删改清单（来自三方调研，施工时逐条核对行号）

信息屏障（SKILL.md:162、:229、:318；task-orchestration.md:552、:607）；测试不可变复述（SKILL.md:164、:230、:319；task-orchestration.md:633-649；verification-flow.md:261-279）；契约裁剪裁量（SKILL.md:99，且与 :318 矛盾）；强制程度矩阵（execution-flow.md:83-126）；AC 类型×证据矩阵（verification-flow.md:164-185）；三种解决路径与报告模板（verification-flow.md:75-149、:198-236）；EXT 真值表与 L2 协议细节（verification-flow.md:394-463，指向 adversarial-review）；模型分档（SKILL.md:193-202）；提交格式重复（SKILL.md:350-378、execution-flow.md:199-212）；交互模式每卡问是否提交（execution-flow.md:188，按 `task/consent-at-action`）；UI 验实现与对齐禁止合并（SKILL.md:212）；传播闸计数阈值（task-orchestration.md:124-131）；每卡基线测试（task-orchestration.md:578-585）。

## 7. 存量与迁移

- 未收尾的旧卡（`待开发` / `进行中` / `review_pending`）没有审查组：首次在该项目跑新版 dev-workflow 时，从 04 定义块「关联需求」取第一个 F 补写 `batch`（`task set --batch`），无 F 的以任务编号为组。已在 `review_pending` 的旧卡原 `batch` 是 drain 批次号，一并改写。realign.md 加这一条。
- 已登记的 `int_review_state`：schema 从未有该字段（只在规格里），无数据迁移。
- 完成门新规则对旧卡的兼容：同一次迁移中，对未收尾且已有代码提交登记的旧卡一次性 `task set --test-exempt-reason "升级前旧卡，无 Commit T"`，donegate 不加特判。
- 关联多个 F 的旧卡：迁移时（realign 的逐项确认里，在任何组审查之前）由用户逐张决定——拆卡，或接受只归第一个 F（其余 F 的审查不覆盖它的改动，在 realign 报告里记明）。未决定前不进入新流程。

## 8. 验收

- 走查一张行为卡（主会话单卡）：不出现测试、实现、契约子代理；产生 Commit T 与 Commit 1；注错在绿之后；登记命令照抄可执行；完成门检查到顺序与冻结；收尾做了 `/sync` 与 Commit 2。
- 走查一批 3 张卡、2 个组（其中一组首卡为 audit、另一张卡依赖它）：每卡 1 个子代理；组齐后立即审，审查材料含组内全部 Commit T 与 Commit 1 且不含别组提交；没有逐卡审查；不发生互相等待。
- 完成门：行为卡既无 `kind=test` 也无免测理由 → 拒绝；只登记 Commit T 没登记代码提交 → 拒绝；`move` 照旧；旧卡兼容。
- 外审：宿主为 Codex 时选 agy，agy 实际读到审查材料并返回可解析结论；宿主为 Claude 时选 codex 或 agy；全不可用 → `EXT_BLOCKED`。
- verify（清审）作为用户入口走组审查，不重复外审。
- health-lint 对 dev-workflow 零告警（含 size-cap）；`check-python.sh` 全过；`git diff --check` 干净；`rg -w 'Test Agent|Impl Agent|INT_REVIEWED|INT_UNRESOLVED|int_review_state' skills` 只剩 dev-flow（不在本次范围）。
- 真实项目各跑一次单卡与批量（不在本机，需用户安排）。

## 9. 风险与留给施工者

- **同一执行者写测试和实现**，可能围绕预想的实现写测试。缓解：Commit T 时实现不存在（顺序由工具查）、注错、组审查看测试是否覆盖 AC。未实测其有效性。
- **问题发现更晚**：跨卡集成问题要到组收尾才审。缓解：§4.5 首卡端到端、逐卡机器门。
- **只有 fast 卡的组不做外审**：比现状（fast 卡在清审时也外审）少一道。这是给档位留的唯一省成本作用；若用户不要，改为所有组都外审即可，不影响其他设计。
- **组粒度依赖拆分质量**：F 过大则审查材料过大。本稿不加阈值，由 system-design 的设计确认负责。
- **keellib 改动与并行化会话冲突**：§4.7 须先与 feat/parallel-dev 对齐再施工。
