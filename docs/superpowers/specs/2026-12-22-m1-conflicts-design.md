# M1：修两处打架与规格失实

> 状态：已实施（3.12.0，constraints v28）· 2026-12-22 · Codex 设计六轮 + 实施两轮 PASS（第 1–2 轮后 01 改为规则单一来源） · 基线 HEAD 3db79e3（分支 `refactor/m1-conflicts`）· 来源：三原则复查的 M1 输入 18 条（S-07 并入 P3-04，按 17 条处理）
> 本段只改文字，不写代码、不新增工具。testing-guide 模板的整体删减是 M2 的事，本段只动与冲突直接相关的行。

## 为什么

用户原话（逐字）：

> 1. 拆分任务，排计划或设计里程碑，要根据MVP原则
> 2. 确定的逻辑和规则使用工具保证，而不是依赖模型解释执行
> 3. 单一职责，同一件事或同一类事不能由两个几以上的skill操作，否则会打架

M1 只处理其中「打架」的部分：同一件事两个 skill 各写一套规则，或者规格写的跟工具、跟别处事实对不上。模型照其中任何一处做，都会走错或卡住。每条只留一种说法，能删就删，能改成指向已有真源就不新写。

## 用户已定

- 排期：M1 → M2 → M3，每段单独升版本、单独审查。
- P2-01：`design/adr-only-revision` 与 `submodule/pointer-drift` 如实改文字，标成人工审查；不实现、不删规则。
- P1-03 不做：需求划了分段，设计、用例、拆任务仍一次覆盖全部 F，只有执行按段走。P1-01 / P1-02 / P1-04 的修法因此都不改成「设计按段切」。
- testing-guide 的通用模板：删（M2 做；本段只删与冲突直接相关的 `traceability-matrix.md` 和骨架节）。
- P3-06 分级刻度：A，code-quality 反馈分级表下加一行「verify 与 adversarial-review 的 P1 = Blocker，P2 / P3 = Suggestion」，放行条件不改。
- P3-08 bugfix 简单路径：B，在 card-flow「无可测行为的卡」旁写明 bugfix 简单流程免哪几步，规则只在 card-flow 一处，bugfix 引用。
- P3-09 / P3-11 01 规则：规则只写一处。01 的写法规则（修订既有条目、inline 建 stub 与回填、里程碑验收状态）只在 requirements 写一处；board、feature、dev-workflow 照旧自己写 01，改为链接这些规则；sync 不改写 01 条目（状态、正文），只报告偏差并路由给 requirements；唯一例外是归档：把已完成内容整段移出 01 仍归 sync（按 `sync/references/archive.md` 现有规则），否则 01 无人归档。（曾选「01 只由 requirements 写」，两轮审查后改为规则单一来源。）
- sync 进度报告：A，删 `00-progress-report.md` 的「总体进度」表，改链接 `keel task list`。
- P2-01「人工审查」的含义：健康回扫报告把这两条列为人工审查项，算法节保留作审查判据。

## 反目标

- 不借修冲突加新规则、新字段、新步骤。修法需要新增规则才成立的，先交用户定（本稿四项已定，见上）。
- 不做篇幅瘦身。规则之间不矛盾、只是重复的，剔除并留给 M2 / 3c。

## 合并落地说明

- sync 的 P3-01 / P3-02 / P3-03 改同一组文件（`sync/SKILL.md`、`absorb-mode.md`、`examples.md`、`health-scoring.md`），下表按文件拆成三行，同一行文字只在一条里改。`absorb-mode.md` 的流程图（:7-30）只在 P3-01 改，P3-02 不再碰。
- testing-guide 的 P3-04 与 P3-05 改的是 `SKILL.md` 的不同段（:103-182 与 :95-99、:301），互不重叠；行号会因前一条删除漂移，按原文定位。
- board 的 02 变更行（`board-protocol.md:127`）同时是 P2-01 的复述（「adr-only-revision 规则兜底」），只在 P3-09 改一次。
- board 的下游同步入口（`board-protocol.md:129`、`board/SKILL.md:107`）因 P3-01 失实，归在 P3-01 改。
- `constraints.md` 被 P2-01（:353）和 P2-10（:530）修改，`spec_version` 一次升到 v28。
- `code-quality/SKILL.md` 被 P3-04（:107、:124）、P3-07（:242-251、:287）、P3-06（:262 表后）修改，段落不重叠。
- P3-09 / P3-11 与 P3-01 都改 `board-protocol.md` §6 表：P3-01 只改「下游影响」行（:129），:122-127 由 P3-09 改。`sync/SKILL.md:87-88` 由 P3-09（:87）和 P3-01（:88）各改一行；`sync/SKILL.md:176`、修复路由表和 `examples.md:30-38`、`:182` 归 P3-09，与 P3-02 改的 :174、:229 不重叠。
- bugfix 的 P3-08 两部分（命名、命令、引用修正；简单流程引用 card-flow）合在一行。

## 改动表

表中「→」左边是原文片段，右边是新文。行号以 3db79e3 为准，漂移时按原文定位。

### 拆任务与需求分段（原则 1）

| # | 问题 | 改动位置 | 修法 | 依据 |
|---|---|---|---|---|
| P1-01 | 拆任务细则一边要求每个 F 先打通最薄端到端路径，一边要求「按下表顺序分组」（基础设施→核心→接口→UI），模板也按四层分节、按层编号，模型会先建完基础设施卡再建 UI 卡，成了横切 | `skills/system-design/references/task-breakdown.md:9`<br>`skills/system-design/references/task-breakdown.md:33`<br>`skills/system-design/templates/task-template.md:52`<br>`skills/system-design/templates/task-template.md:84`<br>`skills/system-design/templates/task-template.md:127`<br>`skills/system-design/templates/task-template.md:162` | (1) :9「按下表顺序分组，每张卡属性表填 `TDD 模式`（测试先行方式）。参照[任务模板]…各层示例写步骤。层级只提供风险信号，执行强度由 [review_profile](…) 决定。」→「每张卡属性表填 `TDD 模式`（测试先行方式）。参照[任务模板]…各层示例写步骤。层级只提供风险信号，不决定卡的分组和先后（先后按上文的端到端路径与依赖），执行强度由 [review_profile](…) 决定。」<br>(2) :33「…可用 `04-dev-tasks-infra.md`（含非编码任务）、`04-dev-tasks-core.md`、`04-dev-tasks-api.md`、`04-dev-tasks-test.md`。」→「…分册按目标或模块命名（`04-dev-tasks-<slug>.md`）。」<br>(3) 模板 :52「### 1. 基础设施 ⚪ 不适用 TDD」→「### F-001: <目标名>」；删 :84「### 2. 核心逻辑 🔴 TDD」、:127「### 3. 接口层 🟢 测试先行」、:162「### 4. UI 层 🟢 测试先行」三行标题（连同其后空行）。各卡属性表的「层级」行不动。 | 先后的真源是同文件 :5（按 F 分批、最薄端到端路径在前）。层级的唯一用途是 :11-16 表里的提议档位。分册文件名的真源是 `devdocs-layout.md:46`（`04-dev-tasks-<slug>.md`），按层命名不是它的要求。grep `按下表顺序` 在 skills 里另一处是 pipeline 现场建议表，与此无关；`04-dev-tasks-core` 只在 migrate 测试夹具里出现，夹具模拟旧文档，不改。 |
| P1-02 | 第 3 步已要求说明最小可交付范围，分段提问却不带上它；用户随手划段时，第一段不保证是这个最小范围 | `skills/requirements/SKILL.md:69` | 「目标清单完成后必须问一次「这些功能要分几段做？每段做完能拿出什么可以实际用的东西？」少确认时并入汇总确认。」→「目标清单完成后必须问一次「这些功能要分几段做？每段做完能拿出什么可以实际用的东西？」，初始时附上第 3 步说明的最小可交付范围供用户参考。少确认时并入汇总确认。」后句「不追问，不代用户划段，也不按优先级或依赖推断。」不动。 | 只把同一 skill :45 已产出的结论带进提问，不加步骤、不替用户划段。grep `分几段\|最小可交付\|分段交付` 共 4 处：:45、:67 标题、:69、`requirements/references/realign.md:32`；realign 那处问的是存量项目「剩余未做的功能」，没有第 3 步，不改。原条目里「模板 P0 改成最小可交付范围内的目标」一半剔除，见「剔除」。 |
| P1-04 | feature 对大功能写「>3 目标 → 按模块拆分为多次迭代」：按模块切是横切，第一次迭代可能什么都用不上；按条数判断又违反 `confirm/route-proposal` | `skills/feature/SKILL.md:104` | 「\| 大规模功能（>3 目标） \| 建议按模块拆分为多次迭代 \|」→「\| 范围大，一次做不完 \| 按 [requirements 分段交付](../requirements/SKILL.md#分段交付) 划里程碑，每段交付一条能实际用上的切片 \|」 | 分段的真源是 requirements 分段交付（:67-74）。计数判据被 `constraints.md:221`「⛔ 不得用条数、行数、比例等计数规则代替判断」明令禁止。grep `按模块拆分\|>3 目标\|多次迭代` 全仓只此一处。同表 :105「需求变更」行在 P3-09 改，本条不碰。 |

### sync 只记录，不改别人的东西（原则 3）

| # | 问题 | 改动位置 | 修法 | 依据 |
|---|---|---|---|---|
| P3-01 | sync 吸收「高风险项」时自己往 02 写接口、往 03 写用例行（示例里 AC 还是 `AC-???`），同时它自己的修复路由表把同样的偏差交给 system-design / verify，两套去向并存 | `skills/sync/references/absorb-mode.md:7-30`（流程图）<br>`:48-84`（高风险表与示例）<br>`:102-107`（报告「需确认变更」）<br>`:117`<br>`skills/sync/SKILL.md:56`<br>`skills/sync/SKILL.md:88`<br>`skills/sync/SKILL.md:134`<br>`skills/sync/SKILL.md:159`<br>`skills/sync/SKILL.md:196`<br>`skills/sync/SKILL.md:246`<br>`skills/board/references/board-protocol.md:129`<br>`skills/board/SKILL.md:82`（只改「03/04 产出…」不动）<br>`skills/board/SKILL.md:107` | (1) absorb-mode 流程图 :7-30 整块换成：「1. 执行标准检查（同 sync）→ 2. 低风险项按下表自动吸收 → 3. 其余偏差列入偏差报告，按 [偏差修复路由](../SKILL.md#偏差修复路由调度器功能) 指派」（同样用代码块画三步）。<br>(2) 删 :48-84 整节「### 高风险（需确认）」连同表格和「高风险处理示例」。<br>(3) 删报告格式里 :102-107「## 需确认变更」小节（标题、表头和两行）。<br>(4) :117「完成一批任务后，快速同步状态」→「完成一批任务后，同步追溯矩阵状态」。<br>(5) SKILL.md :56「✅ 高风险/写入前」→「✅ 写入前」；:88「\| 代码审查后 \| 记录设计决策变更 \|」→「\| 代码审查后 \| 设计决策变更列入偏差报告，交 `/system-design` \|」。<br>(6) :134「低风险偏差自动吸收，高风险需确认。」→「低风险偏差自动吸收，其余列入偏差报告。」<br>(7) :159「自动吸收低风险 → 确认高风险/写入 → 更新文档」→「自动吸收低风险 → 确认写入 → 更新文档」。<br>(8) 删 :196「- [ ] 新增内容必须指定关联编号（AC/F/REQ）」。<br>(9) :246「同一会话内需确认的高风险变更按文档合并…」→「同一会话内需确认的写入按文档合并…」，其余不动。<br>(10) board-protocol :129「建议入口 /sync 或 /verify（用例设计）」→「建议入口 /verify（用例设计）或 /system-design（拆任务）」；board/SKILL.md :107「\| 修订后下游同步 \| `/sync` `/verify`（用例设计） \|」→「\| 修订后下游同步 \| `/verify`（用例设计）、`/system-design`（拆任务） \|」。 | 02 归 system-design、03 归 verify（`devdocs-layout.md:41-44` owner 列）。sync 自己的修复路由（SKILL.md:224-228）已把「设计缺失/漂移」交 system-design、「AC 缺测试」交 verify（用例设计），删掉高风险表后只剩这一种去向。sync 只保留状态字段与照抄台账的低风险吸收（absorb-mode :43-46 原有条件）。grep `高风险\|新增接口\|新增测试\|需确认变更` 在 sync 下的所有命中都已列入；`system-design/references/incremental-design.md:109` 的「新增接口」是兼容性分类，无关。board 把 03/04 下游交给 /sync，但 sync 在本条之后不改 03 用例行和 04 内容，入口随之失实。 |
| P3-02 | sync 按「文件存在 + 测试通过」翻任务状态（move 卡翻已完成、其余翻 review_pending），dev-workflow 已按完成门写过同一字段，同一状态字段两个 skill 按两种判据写；`examples.md` 的版本更直接写「测试通过 → 已完成」 | `skills/sync/references/absorb-mode.md:38`<br>`:98`<br>`skills/sync/SKILL.md:85`<br>`skills/sync/SKILL.md:174`<br>`skills/sync/SKILL.md:229`<br>`skills/sync/references/examples.md:9-13`<br>`:137-139`<br>`:149`<br>`:167`<br>`:180`<br>`skills/sync/references/health-scoring.md:31-40` | (1) 删 absorb-mode :38「任务状态」整行；删报告示例 :98「\| 04-dev-tasks.md \| 任务状态更新 \| 3 \|」。<br>(2) SKILL.md :85「\| 任务完成后 \| 更新测试结果，任务状态按 [ledger/state-writers](…) 处理，无权时交回派你的会话 \|」→「\| 任务完成后 \| 按最新测试报告更新追溯矩阵；任务状态落后列入偏差报告 \|」。<br>(3) :174 与 examples.md :180 同一行「\| `04-dev-tasks.md` \| 任务状态按 [ledger/state-writers](…) 处理，无权时交回派你的会话（…）；执行检查清单 \|」→「\| `04-dev-tasks.md` \| 执行检查清单 \|」。<br>(4) :229「\| 代码已实现文档落后 \| `/sync` \| 状态未更新、新内容未登记，默认流程处理低风险吸收 \|」→「\| 任务状态落后 \| `/dev-workflow` \| sync 只报告状态偏差，开发任务交 dev-workflow 核对；写权见 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义) \|」；并把 health-scoring.md :40「\| Schema drift \| pipeline 的规范回扫 \| … \|」一行移到本表末尾。<br>(5) health-scoring.md :31-40「## 偏差修复路由表」整节换成一句「修复路由见 [SKILL.md § 偏差修复路由](../SKILL.md#偏差修复路由调度器功能)。」<br>(6) examples.md :9-13 表改成三列「检查项 \| 方法 \| 结果」两行：「\| 文件是否存在 \| Glob 检查 `涉及文件` \| 与台账状态不符 → 偏差报告「任务状态落后」 \|」「\| 文件是否有变更 \| git status/diff \| 有未提交变更 → 标注 \|」（删「测试是否通过 → 已完成」行，表头去掉 ledger 链接）。<br>(7) examples.md :137「已完成但未更新:」→「任务状态落后（交 /dev-workflow）:」；删 :149「✅ 已更新 04-dev-tasks.md」；:167「- 2 个任务状态需更新」→「- 2 个任务状态落后（交 /dev-workflow）」。 | 写权的真源是 `ledger/state-writers`（`constraints.md:555-558`），开发期的状态迁移由 dev-workflow 按完成门做（`constraints.md:517-534`、dev-workflow SKILL.md:121 起）；本条只取消 sync 的自动翻状态，不改全仓写权。sync 不登记 `commits`，按完成门它本来就翻不动有测试提交的卡，这条规则要么白跑，要么跟完成门冲突。dev-workflow 收尾调 /sync 时状态已写过。health-scoring.md 是路由表的第二份副本，按「先收回真源再改」并回 SKILL.md，不同步两份。`sync/references/archive.md:235,393` 的状态写入属归档，不动；`health-scoring.md:11`「状态落后」是检测项，仍成立，不动。 |
| P3-03 | sync 工作流第 2 步自己「运行测试」；verify 是跑测试并写 05 报告的一方，dev-workflow 收尾刚跑完后置测试就调 /sync，同一批测试跑两遍，且 sync 没有 verify 的框架探测规则 | `skills/sync/SKILL.md:98`<br>`skills/sync/SKILL.md:202`<br>`skills/sync/references/absorb-mode.md:39`<br>`skills/sync/references/examples.md:27` | (1) :98「├── 运行测试（获取实时结果）」→「├── 读 05-test-report.md 的测试结果（只采用能对应到本项测试的条目；没有对应结果时报告「未核实」，状态不改，不自己跑）」。<br>(2) 删 :202「- [ ] 测试命令使用项目配置的命令」。<br>(3) absorb-mode :39「\| 追溯矩阵状态 \| 对应测试本轮运行通过 \| …」→「\| 追溯矩阵状态 \| [05-test-report.md](../../verify/references/run-and-accept.md#运行测试) 中对应测试通过 \| …」，⛔ 后半句不动。<br>(4) examples.md :27「\| 测试通过 \| 运行测试 \| ✅ 通过 / ❌ 失败 \|」→「\| 测试通过 \| 读 05-test-report.md \| ✅ 通过 / ❌ 失败 \|」。 | 真源：`verify/references/run-and-accept.md:5-16`（命令探测、分层、超时，结果写 05，「只报告，更新交 sync」）；dev-workflow 收尾（SKILL.md:82）按它跑后置测试。不按报告时间判新旧：dev-workflow 收尾在后置测试与 sync 之后还有 Commit 2，按时间判会把刚跑过的报告判旧；报告晚于 HEAD 也证明不了覆盖未提交改动。原修法里「调用方在握手里传入测试结果」需要新增握手字段，不采用。grep `运行测试\|跑测试\|测试命令\|本轮运行` 在 sync 下的 4 处全部列入（examples.md:12 那行在 P3-02 已删）。 |

### 测试规则只留一处（原则 3）

| # | 问题 | 改动位置 | 修法 | 依据 |
|---|---|---|---|---|
| P3-04（含 S-07） | testing-guide 的骨架约束要求「必须用 `test.skip()` / `test.todo()` 标未实现测试」，单卡流程要求行为卡的新测试在旧代码上失败、Commit T 不留 skip/todo，照 testing-guide 做拿不到红测试；骨架由 testing-guide 和 dev-workflow 两处定义。code-quality 还允许「S2/S3 骨架阶段」留 `test.skip`，并要求「S4/S6/S7 后清除」——阶段名已不存在，清除要求还跟测试冻结冲突（Commit T 之后不能改测试文件） | `skills/testing-guide/SKILL.md:103-182`<br>`skills/code-quality/SKILL.md:107`<br>`skills/code-quality/SKILL.md:124` | (1) 删 testing-guide :103-182 整节「## 测试骨架生成」（自说明规范、流程、示例、约束、协作表，连同节末 `---`）。<br>(2) code-quality :107「\| 临时脚手架 \| 仅限 S2/S3 骨架阶段（TODO / `test.skip`/`todo` / 纯 AAA 占位）；S4/S6/S7 后必须清除 \|」→「\| 临时脚手架 \| 只允许[骨架生成约束](../dev-workflow/references/skeleton-examples.md#骨架生成约束)列出的占位；⛔ 不留 TODO、`skip`、`todo` \|」。<br>(3) :124「S4/S6/S7 后残留骨架脚手架注释」→「残留骨架生成约束以外的脚手架注释」。 | 真源：`shared/card-flow.md:19-21`（新测试应失败、`skipped/todo = 0`、Commit T 后不改测试）与 `dev-workflow/references/skeleton-examples.md:99-105`（骨架约束，含「测试名必须说明验证的行为」「不写 keel 编号」「Commit T 里不留 skip/todo」）。testing-guide 删掉的「测试名自说明」在其单元测试约束（:65）已有，「不写 `@verifies`」在 code-quality 黑名单（:118）已有，不另并入。grep `skip\|todo\|骨架` 的其余命中：`run-and-accept.md:11`、`constraints.md:507`、`dev-workflow/SKILL.md:34` 都是「skipped/todo = 0」，同向；`jest-vitest.md:795-799` 是框架 API 说明；`dev-workflow/references/realign.md:56,70` 是迁移历史记录；README.md:99「骨架优先」不涉及 skip。 |
| P3-05 | testing-guide 带一份追溯矩阵模板，没有「变更来源」列，✅ 只要求有用例；03 矩阵归 verify，✅ 要求用例 + 变更来源 + 测试通过。同一张矩阵两套格式、两种 ✅ | `skills/testing-guide/templates/traceability-matrix.md`（整份）<br>`skills/testing-guide/SKILL.md:95-99`<br>`skills/testing-guide/SKILL.md:301` | (1) 删 `testing-guide/templates/traceability-matrix.md`。<br>(2) :97-99「- [ ] 每个需求必须有对应测试\n\n> 模板见 [templates/traceability-matrix.md](…)」→「- [ ] 每个需求必须有对应测试（追溯矩阵格式与状态见 verify [用例设计 § 追溯矩阵](../verify/references/case-design.md#追溯矩阵)）」。<br>(3) 删模板索引 :301「\| [traceability-matrix.md](…) \| 需求追溯矩阵 \|」行。 | 真源 `verify/references/case-design.md:77-112`。grep `traceability-matrix` 全仓只有这两处引用。整份删文件属本条冲突的直接修法，不是 M2 的模板大删。 |

### 重构、缺陷修复、评审回写（原则 3）

| # | 问题 | 改动位置 | 修法 | 依据 |
|---|---|---|---|---|
| P3-07 | 重构流程与入场门 code-quality 与 refactor 各写一份：code-quality 是「有测试→继续、低风险有完善测试→直接重构」，refactor 是「覆盖达到 testing-guide 达标值」，松紧不同 | `skills/code-quality/references/refactor-signals.md:1`<br>`:3`<br>`:20-55`<br>`skills/code-quality/SKILL.md:242-251`<br>`skills/code-quality/SKILL.md:287` | (1) 删 refactor-signals :20-55（「重构流程」「范围约束」「风险评估」三节）；:1 标题「# 重构信号与流程」→「# 重构信号」；:3「系统性重构工作流（范围分析 + 测试门禁）用 `/refactor`。」→「执行重构（入场门、小步验证、范围）用 `/refactor`。」<br>(2) code-quality :244-251（「安全约束（不可降）：」四条清单与其后一段）→ 两行：「- [ ] **不在添加功能时重构**。执行重构（入场门、小步验证、范围）用 `/refactor`。」「Code Smells 触发信号见 [references/refactor-signals.md](references/refactor-signals.md)。」<br>(3) :287「Code Smells 信号、重构流程、风险评估」→「Code Smells 信号」。 | 入场门真源：`refactor/SKILL.md:24-44`（含 :385「覆盖不足时必须先补充测试」、`refactor/references/error-handling.md:34`）。保留「不在添加功能时重构」一句，它约束的是写功能，不属重构执行。grep `重构前\|先补测试\|先补充测试\|refactor-signals` 的命中全部在上列与 refactor 自身内。smells 表两处重复（特性依恋、数据泥团）不矛盾，剔除，见「剔除」。 |
| P3-08 | bugfix 简单路径自带一套「写失败测试→修复→跑测试→提交」，没有 card-flow 的 Commit T、注错和冻结检查，keel 项目修 bug 的门槛比非 keel（dev-flow）还低；还自带测试命名（`should X when Y`，testing-guide 要求沿用项目惯例）、硬编码 `npm test`；复杂路径写「委托 dev-workflow 按任务范围执行 Step 3–5」，指的是 bugfix 自己的步骤 | `skills/shared/card-flow.md:3`<br>`skills/shared/card-flow.md:29`（「无可测行为的卡」节后新增一节）<br>`skills/bugfix/SKILL.md:81-87`<br>`skills/bugfix/SKILL.md:92-93`<br>`skills/bugfix/SKILL.md:120-128`<br>`skills/bugfix/SKILL.md:239` | 用户已选 B。(1) card-flow :3「dev-workflow 与 dev-flow 共用本文；各自的 SKILL.md 只写下面四个插槽的取值…」→「dev-workflow 与 dev-flow 共用本文，bugfix 简单流程按 [§bugfix 简单流程](#bugfix-简单流程) 用其中一部分；各自的 SKILL.md 只写插槽取值和本 skill 独有的规则…」，后半句不动。<br>(2) card-flow「无可测行为的卡」节后加一节：「## bugfix 简单流程\n\nkeel 项目的简单缺陷（[bugfix](../bugfix/SKILL.md) 简单流程）只做第 1、2、4、6 步：验收依据是复现条件与已证实的根因，第 2 步的失败测试就是缺陷复现。免第 3 步的独立 Commit T、第 5 步注错和第 7 步的冻结检查，测试与修复同一次提交，提交登记写进该缺陷记录的「修复提交」。」<br>(3) bugfix :81 标题下加一行「按 [card-flow § bugfix 简单流程](../shared/card-flow.md#bugfix-简单流程) 做，本节只写缺陷特有的部分。」；删 :83-87「### 测试命名规范」及其代码块；:92-93 示例 `it('should <预期行为> when <条件>', () => {` →「`it('<说明预期行为的测试名，沿用项目惯例>', () => {`」，:92 注释不动；:101-106「验证测试有效性」（测试通过 → Bug 未复现）是缺陷特有，保留。<br>(4) :120-128 Step 5 代码块（两条 `npm test`）→「按 verify [运行测试](../verify/references/run-and-accept.md#运行测试) 确定测试命令，先跑新增的修复测试，再跑全部测试。」:130-132 三条判定不动。<br>(5) :239「根因证实后委托 dev-workflow 按任务范围执行 Step 3–5。」→「根因证实后委托 dev-workflow 执行这些任务。」 | 免哪几步只写在 card-flow 一处，bugfix 只引用；免掉的三步正是 bugfix 现行简单流程本来就没有的，行为不变，只是把差异写明。命名真源 `testing-guide/SKILL.md:242-246`；命令探测真源 `run-and-accept.md:7`；dev-workflow 做卡按 card-flow。grep `card-flow` 的其余引用方（dev-flow、dev-workflow、auto-mode、skeleton-examples、rewrite-flow）引用的是步骤或提交条件，不受影响；`docs/architecture.md:358` 是 2026-12-21 的历史记录，不改。 |
| P3-09 / P3-11 | 01 的写法规则散在三处且互相打架：board S6 自带一套修订规则（编号不变、F 行「变更历史」记 `评审修订(<条目号>) <日期>`、标废弃不物理删），feature 写「在原 F-XXX 下标注变更」，requirements 却规定增量「不得删除或覆盖」；inline stub 模板和回填协议只在 dev-workflow 私有文档里，stub 文案又让用户去 /requirements 回填。board 的 02 修改自己写一套「影响分析→正文修订→ADR」，与 system-design 增量设计重复；sync 写 01 目标状态、「需求变更后更新需求文档」，并按「关联测试通过」自判 AC 已满足 | **requirements（规则唯一来源）**<br>`skills/requirements/SKILL.md:21`（选择模式表）<br>`skills/requirements/SKILL.md:47`<br>`skills/requirements/references/incremental-mode.md`（:43「## 返回值」前加两节）<br>`skills/requirements/templates/requirements-template.md:85`<br>`skills/requirements/references/design-context.md:77`<br>**board**<br>`skills/board/references/board-protocol.md:122-127`（§6 表）<br>`skills/board/SKILL.md:82`<br>`skills/board/SKILL.md:98`<br>**feature**<br>`skills/feature/SKILL.md:76`<br>`skills/feature/SKILL.md:105`<br>**dev-workflow**<br>`skills/dev-workflow/references/inline-entry.md:11`<br>`:12`<br>`:14`<br>`:24-46`（01 stub 模板）<br>`:88-104`<br>`:110`<br>`:115`<br>`skills/dev-workflow/references/task-orchestration.md:196`<br>**sync**<br>`skills/sync/SKILL.md:87`<br>`skills/sync/SKILL.md:176`<br>`skills/sync/SKILL.md:224-230`（修复路由表）<br>`skills/sync/references/examples.md:30-38`<br>`skills/sync/references/examples.md:182` | 用户最终决定：规则只写一处。01 的写法规则只在 requirements；board、feature、dev-workflow 照旧自己写 01，各处删掉自带的规则改为链接；sync 不改写 01 条目（状态、正文），归档把已完成内容整段移出 01 仍归 sync（archive.md 现有规则，唯一例外）。<br>**requirements**<br>(1) 增量细则 :43「## 返回值」前加两节，内容原样搬来，不新写、不统一格式：<br>「## 修订既有条目<br>修改已有 01 条目按来源分列，各自沿用原规则，不互相套用（board、feature 与本 skill 都链接本节）。<br>**评审回写**（原 board-protocol :122-124、:126 四行，含「一致性保障」列原样搬来）：存量 US / CON 只读，修改意见转为新增需求建议；修改既有条目直接修订正文，编号不变，REQ/AC 表结构零改动，在所属 F 行「变更历史」列记 `评审修订(<条目号>) <日期>`，修订后校验 F→REQ→AC 无断链并同步追溯矩阵；无所属 F 的章节级修订，能关联受影响 F 就登记该 F 行，否则在被修订章节末尾追加 `> 评审修订 <日期>:<变更摘要>`；删除条目标废弃不物理删（状态列或前缀标注），保留编号占位，物理清理属 sync 归档。<br>**需求变更**（原 feature :105）：在原 F-XXX 下标注变更，更新 REQ/AC/测试，记录原因。」<br>「## inline 条目<br>dev-workflow 轻量入口建 stub 和回填时按本节写 01（原 inline-entry :24-46、:88-104 原样搬来）。<br>- stub：文件不存在时按下方模板建最小骨架；已存在时在 `## 4. 验收标准` 下创建或复用 `### Inline stubs(待回填)` 小节追加，不动其他章节。模板原样（`generated_by: dev-workflow(inline-entry)` 不改，提示行改为「F/REQ 与完整章节待回填(/dev-workflow)」）。<br>- 回填（仅手动，用户发起，由 dev-workflow 执行）：预检—写入—恢复—收尾校验四步，原文照搬（含补 01 / 03 矩阵行、改 04 条目与 `task set --batch`）。」<br>(2) SKILL.md :21「初始 / 增量」行原话列末尾加「，修订已有条目」；:47「5. 增量不得删除或覆盖已有内容，标注…」→「5. 增量只追加，不删除或覆盖已有内容；修订已有条目按[修订既有条目](references/incremental-mode.md#修订既有条目)。标注…」，后半句不动。<br>(3) requirements-template :85「由 `dev-workflow` 在段末停点得到用户答复后写入（随 Commit 2 文档提交）。」→「只由 `dev-workflow` 在段末停点得到用户「能用」的答复后写 `✅ 已验证`（随 Commit 2 文档提交），⛔ 不推断。」（与 requirements SKILL :72 同一说法；这是渲染进用户项目的模板，不算副本）。<br>**board**<br>(4) board-protocol §6 表删 :122「存量 US / CON」、:123「修改既有条目」、:124「01 章节级修订」、:126「删除条目」四行，换成一行「\| 01 既有条目的修改、删除、章节级修订 \| 按 requirements [修订既有条目](../../requirements/references/incremental-mode.md#修订既有条目) 的「评审回写」 \| 同左 \|」；:125「新增条目」行见第 (5) 项；:127「02 设计变更」行 →「\| 02 设计变更 \| 按 system-design [增量设计](../../system-design/SKILL.md#增量设计) 修订正文，涉决策补 ADR \| 按 system-design 自查清单 \|」（同时消掉 P2-01 的「adr-only-revision 规则兜底」）。§7 批次写入协议不动。<br>(5) board/SKILL.md :82「…执行:编号不变、变更历史落所属 F 行、新增委托 `/requirements`（初始或增量）、删除标废弃、02 走增量设计+ADR、…」→「…执行:01 修订按 requirements 修订既有条目规则、新增委托 `/requirements`（初始或增量）、02 按 system-design 增量设计规则修订、…」，其余不动；:98「回写不破坏编号与追溯链(编号不变/新增续编/删除标废弃)」→「回写不破坏编号与追溯链(按 requirements 修订既有条目规则)」；board-protocol.md:125「新增条目」行括号「(编号续编/矩阵更新/原始需求登记)」→「(写法按 requirements 增量规则)」，委托 `/requirements` 与握手 `task` 不动。<br>**feature**<br>(6) :76「- 仅追加，标注功能版本和日期，不删除或覆盖既有内容。先扫描…」→「- 新增内容仅追加，标注功能版本和日期，不删除或覆盖既有内容；修改既有 01 条目按下表「需求变更」行。先扫描…」，后半句不动。:105「\| 需求变更（非新增） \| 在原 F-XXX 下标注变更，更新 REQ/AC/测试，记录原因 \|」→「\| 需求变更（非新增） \| 按 requirements [修订既有条目](../requirements/references/incremental-mode.md#修订既有条目) 的「需求变更」改 01 \|」。<br>**dev-workflow（照旧自己写，改链接）**<br>(7) inline-entry :11「…文件不存在则按下方模板创建最小骨架。」→「…01 按 requirements [inline 条目](../../requirements/references/incremental-mode.md#inline-条目) 的模板写，04 按下方模板，文件不存在时建最小骨架。」；:14 `inline/backfill-manual` 整句 →「`inline/backfill-manual`:回填仅手动执行(不做任何 skill 的自动识别),由本 skill 按 requirements [inline 条目](…) 的回填规则执行。」；:13 `inline/upstream-optional` 句中「缺口显式标记 `—(inline)`」→「缺口按 requirements [inline 条目](…) 模板显式标记」，其余（允许缺上游、下游速查表入口）不动；:12 `inline/provenance-marker` 整句 →「`inline/provenance-marker`:01 stub 的来源标记按 requirements [inline 条目](…) 的模板;04 条目标注 `来源: inline`;追溯矩阵照常引用该编号;`grep "来源: inline" docs/devdocs/` 即未回填台账。」；删 :24-46「### `01-requirements.md`」小节（模板已搬走），「## stub 模板」下只留 04。<br>(8) :88-104「## 回填协议(仅手动;预检-写入-恢复)」整节 →「## 回填\\n\\n用户主动发起（如「把 T-XX 的 inline 需求正式化」）时，本 skill 按 requirements [inline 条目](…) 的回填规则执行。」<br>(9) :110「\| `requirements`(后续正式化) \| **正常工作**:01 已存在 → 增量模式,全文件扫号续编 \| 无需改动 \|」→「\| `requirements` \| **正常工作**:初始或增量按其[选择模式](../../requirements/SKILL.md#选择模式)判定;inline 正式化走本文件 [§回填](#回填) \| 无需改动 \|」；:115「回填(见上方手动回填协议)」→「回填(见 [§回填](#回填))」。<br>(10) task-orchestration :196「「能用」→ 只写该 M 的 01 §2.5 验收状态 = ✅ 已验证（随 Commit 2 提交）」→「「能用」→ 按 [requirements 分段交付](../../requirements/SKILL.md#分段交付) 登记本 M 的验收结果（随 Commit 2 提交）」，用户答复分支不动。<br>(13) design-context :77「\| 设计完成后、拆任务之前 \| 追加到 01-requirements.md；已完成的 API 设计可能需要局部调整 \| system-design（拆任务阶段）启动时检查并回填 \|」→「\| 设计完成后、拆任务之前 \| 01 设计资产更新走下表 `post-design` 路由（:99，由 requirements 写）；已完成的 API 设计可能需要局部调整 \| system-design（拆任务阶段）启动时评估 API 设计影响 \|」。<br>**sync（不改写 01 条目；归档例外）**<br>(11) sync :87「\| 需求变更后 \| 更新需求文档、影响分析 \|」→「\| 需求变更后 \| 核对追溯状态；需求修订交 `/requirements` \|」；删 :176「\| `01-requirements.md` \| 目标实现状态（如有状态列） \|」与 examples.md :182 同一行；修复路由表（:224-230）加一行「\| 01 状态落后 \| `/requirements` \| sync 只报告，不改写 01 条目 \|」。<br>(12) examples.md :30-38「### 3. 功能实现检查」的表 →「\| 条目 \| 检查方法 \|」三行：「\| F-XXX \| 关联任务状态与 01 目标状态不符 → 列偏差 \|」「\| REQ-XXX / AC-XXX \| 核对 verify（运行与验收）已给出的结论；与 01 不符列偏差，没有结论列「未验收」 \|」「\| 01 的修改 \| 交 `/requirements` \|」，删「关联测试通过 → 已满足 / 已验收」的判据。 | 01 的 owner 是 requirements（`devdocs-layout.md` owner 列），写法规则收到它那里；谁动手不变，所以不需要委托机制，也不给任何 skill 加工具。两种修订记账格式原样保留、并列写在同一处（Codex 第二轮第 5 条）。里程碑验收状态的规则本来就只在 requirements SKILL :72，dev-workflow 的动作行只补链接。sync examples 的「关联测试通过 → AC 已满足」与 `trace-mode.md:42`「判定 AC 是否满足属 verify」冲突，一并改为只核对 verify 结论。grep `标废弃\|变更历史」列\|评审修订(\|在原 F-XXX 下标注\|回填协议` 的其余命中在 requirements 新节内；`docs/architecture.md:371` 是 board 上线时的历史记录，不改。 |
| P3-12 | 路由规则写「当前状态只以 04 生成区或 `keel task list` 为准；其他文档链接台账，不复制进度数字」，agent-memory 仍提取「活跃任务 + 进度」进 AGENTS.md，dev-workflow 收尾替换 AGENTS.md「当前状态」里的任务编号，onboard 的 00-context 写完成率表和任务清单 | `skills/agent-memory/SKILL.md:70`<br>`skills/agent-memory/SKILL.md:94`<br>`skills/agent-memory/SKILL.md:231`<br>`skills/agent-memory/templates/memory-template.md:44`<br>`skills/dev-workflow/SKILL.md:82`（末句）<br>`skills/onboard/SKILL.md:101-102`<br>`skills/onboard/SKILL.md:190-203`<br>`skills/onboard/SKILL.md:212-215`<br>`skills/onboard/SKILL.md:268-269`<br>`skills/onboard/SKILL.md:284-285`<br>`skills/onboard/SKILL.md:337`<br>`skills/onboard/SKILL.md:385`<br>`skills/retrofit/SKILL.md:245`<br>`skills/retrofit/templates/baseline-template.md:139`<br>`skills/system-design/templates/task-template.md:233` | (1) agent-memory :70「\| 04-dev-tasks.md \| 活跃任务 + 进度 \|」→「\| 04-dev-tasks.md \| 台账链接（不复制进度） \|」；:94「├── 活跃任务 + 进度」→「├── 台账链接」；删 :231「\| 任务完成轻量更新 \| `/dev-workflow` \| …内联替换「当前状态」… \|」整行。<br>(2) memory-template :44「- <任务台账或状态文档链接；有必要且能维护时才保留当前任务摘要>」→「- <任务台账链接：`04-dev-tasks.md` 生成区或 `.keel/bin/keel task list`>」。<br>(3) dev-workflow :82 删末句「AGENTS.md 只在「当前状态」节已有任务字段时做文本替换，⛔ 不改其他章节、不新增进度快照。」<br>(4) onboard :101-102「├── 当前进度 / └── 待办任务」两行删，:100「├── 技术架构」改「└── 技术架构」。<br>(5) :190-203（4.1 总体进度、4.2 最近完成、4.3 当前进行中）→ 一行「当前任务以 `.keel/bin/keel task list` 为准，本文不复制进度数字。」；4.4 未提交变更不动。<br>(6) :212-215（5.1 下一步任务表）→ 一行「可开工任务：`.keel/bin/keel task list --ready`。」；5.2 阻塞项不动。<br>(7) :268-269「2. 查看"当前进行中"任务状态 / 3. 从"下一步任务"继续开发」→「2. 运行 `.keel/bin/keel task list --ready` 查看可开工任务」，后一条序号顺延。<br>(8) 删 :284「\| 当前进度 \| … \|」与 :285「\| 待办任务 \| … \|」两行提取规则。<br>(9) :337「当前进度：8/12 任务已完成 (67%)」→「当前任务：见 `.keel/bin/keel task list`」。<br>(10) 删 :385「\| 进度信息过时 \| `/sync` \| 先同步文档状态 \|」行。<br>(11) retrofit :245「（→ `00-context.md`）」→「（分支与未提交改动 → `00-context.md`；完成率与待办 → `.keel/bin/keel task list`）」；baseline-template :139「\| 当前分支 / 未提交改动 / 完成率 / 待办 \| `docs/devdocs/00-context.md` \|」拆成两行「\| 当前分支 / 未提交改动 \| `docs/devdocs/00-context.md` \|」「\| 完成率 / 待办 \| `.keel/bin/keel task list`（不复制） \|」。<br>(12) task-template DoD 删 :233「- [ ] AGENTS.md 状态已更新（若有）」，不替换。 | 真源：memory-template :74（渲染进用户 AGENTS.md 的路由规则）与 agent-memory :150 自己的分流表（「任务台账；AGENTS.md 按需链接」）。onboard :385 让 /sync 刷新进度，P3-02 后 sync 不再写任务状态，这一行同时失实。grep `活跃任务\|进度快照\|进度数字\|当前状态」` 命中全部已列；`docs/architecture.md:354` 是历史说明，不改。retrofit :245 与 baseline-template :139 把完成率、待办路由到 00-context，onboard 改完后这两处失实，一并改。sync 的进度报告见 P3-13。 |
| P3-13（新） | sync 的 `00-progress-report.md` 复制一份完成率表，与路由规则「不复制进度数字」冲突（核对 P3-12 时发现） | `skills/sync/SKILL.md:166`<br>`skills/sync/references/examples.md:89-97`<br>`skills/sync/references/examples.md:162` | 用户已选 A。(1) SKILL.md :166「包含总体进度、偏差汇总、下一步建议。」→「包含偏差汇总、下一步建议；任务进度只链接 `.keel/bin/keel task list`，不复制数字。」<br>(2) examples.md :89-97「## 总体进度」及其表 →「## 任务进度\n\n见 `.keel/bin/keel task list`（不复制数字）。」<br>(3) examples.md :162「任务进度: 8/12 完成 (67%)」→「任务进度: 见 `.keel/bin/keel task list`」；:163 测试覆盖行是 03 矩阵统计，不动。 | 真源同 P3-12（memory-template :74）。grep `完成率\|总体进度\|[0-9]/[0-9]* 完成` 的其余命中：`sync/references/audit-mode.md:38`「✅ 3/3 完成」是 F 任务闭环检查的判定输出，不是进度快照，不动；retrofit、baseline-template 已在 P3-12 处理。 |

### 审查分级（原则 3）

| # | 问题 | 改动位置 | 修法 | 依据 |
|---|---|---|---|---|
| P3-06 | code-quality 声称 Blocker / Suggestion 是全仓元语义，verify 与外审却输出 P1 / P2 / P3；组审查按「verify 与外审都无 Blocker」放行，全仓没有两套刻度的对应，verify 报 P2 时放不放行只能临场定 | `skills/code-quality/SKILL.md:262`（反馈分级表后）<br>`skills/dev-flow/SKILL.md:68` | 用户已选 A。(1) code-quality 反馈分级表（:258-264）后加一行：「> verify 与 adversarial-review 的 P1 = `[Blocker]`，P2 / P3 = `[Suggestion]`。」<br>(2) dev-flow :68「契约内 critical（含通用不变量…）」→「契约内 Blocker（级别见 [`/code-quality` 反馈分级](../code-quality/SKILL.md#反馈分级)；含通用不变量…）」，其余不动。 | 放行条件不改。grep 放行与分级的说法：`verification-flow.md:38` 已写「反馈分级元语义以 code-quality 反馈分级表为准」，:60-62、:53 与 `constraints.md:540`「无 Blocker」、`card-flow.md:37`、`dev-workflow/SKILL.md:104`、`auto-mode.md:36` 都经它落到这张表，不再各写；`verify/SKILL.md:32`「P1 阻塞、P2 不阻塞」、`p-severity-rubric.md:33-35`、`adversarial-review/SKILL.md:382`「blockers 列出确认的 P1」与新行同向；`ui-quality-checklist.md:14` 只对比两种报告形态。dev-flow 的「critical」是第三种叫法，改成指向同一张表。`p-severity-rubric.md:5`「与 P0-P2 优先级互不映射」说的是优先级，无关。 |

### 工具没在跑的检查、复述与工具不符（原则 2）

| # | 问题 | 改动位置 | 修法 | 依据 |
|---|---|---|---|---|
| P2-01 | `design/adr-only-revision` 与 `submodule/pointer-drift` 脚本只打印 `not_implemented`，规格却写「需 Agent 按本文算法补执行」，并在多处说这两条「捕捉」「兜底」退化症状，实际没有工具在跑 | `skills/pipeline/references/health-lint-implementation.md:8`<br>`:15`<br>`:39`<br>`:59`<br>`:80`<br>`:168`<br>`:311-312`<br>`skills/pipeline/references/realign-scope-health.md:24-26`<br>`:45`<br>`:49`<br>`:51`<br>`:90-91`<br>`skills/verify/references/consistency.md:33`<br>`skills/workspace-topology/references/protocol.md:90`<br>`:221`<br>`skills/shared/constraints.md:353`<br>`docs/architecture.md:53`<br>`:76`<br>`:83`<br>`:85`<br>`:211`<br>`:366`<br>`:381`<br>（`board-protocol.md:127` 在 P3-09 改） | 用户已定：如实改文字，标成人工审查。统一说法：「脚本未实现，属人工审查：健康回扫报告把它列为人工审查项，⛔ 不当作 pass，也不当作已有自动保障」。<br>health-lint-implementation：:8 末句「余下 2 条脚本未实现，算法写在本文，由 Agent 执行。」→「余下 2 条脚本未实现，属人工审查，本文给出审查判据。」；:15「2 条未实现 rule 的算法」→「2 条人工审查 rule 的判据」；:39 首句「…脚本输出 `not_implemented`，需 Agent 按本文算法补执行。」→「…脚本未实现（输出 `not_implemented`），属人工审查：健康回扫报告列为人工审查项，判据见下文，⛔ 不当作 pass。」；:59「…⛔ **不得当作 pass**，这两条按下文算法补执行。」→「…⛔ **不得当作 pass**，这两条列为人工审查项。」；:80「Agent 执行的两条 rule 按各自的严重度并入结论」→「人工审查的两条 rule 审出问题时按各自的严重度并入结论」；:168「本 rule 把它落地为可自动扫描的检测。」→「本 rule 给出人工审查判据（脚本未实现）。」；:311、:312 的「（Agent 执行）」→「（人工审查）」。<br>realign-scope-health：:24-26「余下 2 条（…）仍按 [health-lint-implementation.md](…) 的算法执行。」→「余下 2 条（…）脚本未实现，列为人工审查项（判据见 [health-lint-implementation.md](…)）。」；:45 表格里「`design/adr-only-revision`（[新增]）」→「`design/adr-only-revision`（[新增]，人工审查）」、「`submodule/pointer-drift`（[新增]，仅 shell）」→「`submodule/pointer-drift`（[新增]，仅 shell，人工审查）」，同行 `layout/unknown-path` 不动；:51「（rule 清单与维度归属以该文件 Rule 集表为权威；判定以脚本为准）」→「（rule 清单与维度归属以该文件 Rule 集表为权威；已实现规则的判定以脚本为准，`design/adr-only-revision` 与 `submodule/pointer-drift` 按该文件的人工审查判据）」；:49「已由编号文件结构 + `state/*`、`design/adr-only-revision` 症状规则承载」→「已由编号文件结构 + `state/*` 症状规则部分承载（`design/adr-only-revision` 为人工审查）」；:90、:91 两行末尾补「，人工审查」。<br>verify consistency :33「委托 health-lint `design/adr-only-revision` 同款算法（详见 …）」→「人工审查，判据见 [health-lint-implementation.md § design/adr-only-revision](…)（脚本未实现）」。<br>workspace-topology protocol :90「对应 `submodule/pointer-drift` rule」→「对应 `submodule/pointer-drift` rule（脚本未实现，属人工审查）」；:221「→ `submodule/pointer-drift` health rule（…）」→「→ `submodule/pointer-drift` health rule（人工审查，…）」。<br>constraints :353「部分退化症状由 `state/total-size-cap`、`state/line-length-cap`、`design/adr-only-revision` 捕捉。」→「部分退化症状由 `state/total-size-cap`、`state/line-length-cap` 捕捉；`design/adr-only-revision` 脚本未实现，只作人工审查判据。」<br>architecture.md：:53「`health/dead-link` + `design/adr-only-revision` 覆盖两类主症状」→「`health/dead-link` 覆盖一类主症状（`design/adr-only-revision` 脚本未实现，属人工审查）」；:76「schema-drift + `design/adr-only-revision`」→「schema-drift + `design/adr-only-revision`（人工审查）」；:83「2 条 not_implemented（…）」→「2 条脚本未实现、属人工审查（…）」；:85「目前由 Agent 按算法执行」→「属人工审查」；:211 括注「`design/adr-only-revision`（决策被就地改写、与正文混编）」→「`design/adr-only-revision`（决策被就地改写、与正文混编；脚本未实现，靠人工审查）」；:366「dead-link + adr-only-revision」→「dead-link；adr-only-revision 为人工审查」；:381「现役 `state/*`、`adr-only-revision` 只兜**部分**退化症状」→「现役 `state/*` 只兜**部分**退化症状（`adr-only-revision` 为人工审查）」。 | 事实：`health-lint.py:14-16` 与 :1091 只报 not_implemented，没有执行这两条的任何代码；`system-design` 自检清单那条硬约束（`health-lint-implementation.md:167` 引用）不动。算法节正文（:165-260、:261-310）保留作人工审查判据，不删规则，与用户所定一致。`realign-scope-health.md:105` 的 `adr_only_revision_commits` 报告字段与 :146 修复路由行描述的是审出结果后的去处，人工审查也适用，不改。grep `adr-only-revision\|pointer-drift\|not_implemented\|补执行\|Agent 执行` 的命中全部已列。 |
| P2-10（部分） | dev-workflow 的 move 档规则让执行者先按「胶水允许 / 视为改逻辑」清单自判，清单跟 `movecheck` 的判定不一致（如带字面量的调用，规格算胶水，工具算逻辑），完成门却按工具判；constraints 逐字复述完成门的测试文件路径规则 | `skills/dev-workflow/references/verification-flow.md:82-84`<br>`skills/shared/constraints.md:530` | (1) verification-flow :82「- 胶水允许：…」、:83「- 视为改逻辑：…」、:84「- 执行者交卡前先按上述规则自判，不合规自己升 `guarded`；合规的胶水清单随交卡发回，…」三行 →「- 判定以 `move-check` 输出为准：胶水清单里有标为逻辑的行 → 不是纯移动，升 `guarded`，进组审查。执行者交卡前先跑一次，不合规自己升 `guarded`；合规的胶水清单随交卡发回，派单方按批过目一次，不逐卡审。」<br>(2) constraints :530「- 测试文件的路径规则：任一目录段为 `test`、…、`*_spec.*`。测试提交里的其他文件…」→「- 测试文件按 `keellib/donegate.py` 的 `TEST_DIRS` / `TEST_PATH_PATTERNS` 识别。测试提交里的其他文件（必要的骨架）不冻结；一个测试文件都识别不出的测试提交 → 被拒。」 | 判定真源：`keellib/movecheck.py:20-30`（`_NOT_LOGIC` / `_LOGIC`）、`donegate.py:14-16`；完成门对 move 卡已强制（`constraints.md:526`）。constraints :519 已写「判定细节以工具为准」，:530 改成指针与它一致。grep `胶水\|__tests__` 其余命中：verification-flow :81（move-check 输出说明，保留）、executor-mode.md:29（交卡字段名，保留）、testing-guide 模板里的框架配置示例，无关。本条其余部分剔除，见「剔除」。 |

## 剔除

| # | 原问题 | 剔除原因 | 留给 |
|---|---|---|---|
| P2-13 | AGENTS.md ≤ 60 行在 agent-memory 内写了 6 次 | 6 处都写 60 行，说法一致，没有打架，也没有与工具不符的声称；属复述瘦身。 | M2 / 3c |
| P1-02 的后一半 | 模板 P0 改成「最小可交付范围内的目标」 | P0 还是用例覆盖义务的依据（`case-design.md:3`「P0 必须全部覆盖」、`testing-guide/SKILL.md:90`「P0 场景必须 100% 覆盖」），改定义会连带改变测试义务；而且 P0 与最小范围两种说法本身并不矛盾。 | 不处理 |
| P2-10 的其余部分 | 完成门表「何时查」列、「已知限制」、`--ready` 判据、`dev-workflow/SKILL.md:140` 括号枚举 | 逐条核对与工具一致（`READY_DEP_STATES = ("review_pending", "已完成", "已归档")`，donegate 各项检查时机与表一致）；`--ready` 判据还被 `dev-workflow/SKILL.md:68`、`task-orchestration.md:97` 用作会话内判断依赖的依据，删掉会让这两处失去判据。不打架，属瘦身。 | M2 / 3c |
| P3-07 的后一半 | Code Smells 表（特性依恋、数据泥团）在 code-quality 与 refactor 各列一次 | 两处内容一致，不矛盾，属复述。 | M2 / 3c |

## 遗留（本段不动）

- `docs/architecture.md:358`、`:371` 是历史记录，card-flow 共用方和 board 修订规则变化不回写历史条目。

## 版本

- `.claude-plugin/plugin.json` 与根 `plugin.json` 的 `version`：3.11.0 → 3.12.0。
- `skills/shared/constraints.md`：`spec_version: shared-constraints.v27` → `shared-constraints.v28`，`spec_version_notes` 顶部加一行：「v28 = M1 修冲突：`design/adr-only-revision` 如实标为人工审查；完成门测试文件路径规则改为指向 donegate.py」。
- 不 push，不提交（实施时再按 Conventional Commits 提交）。

## 验证

1. 残留 grep。每条只查被删掉或被改掉的那句原文，期望 0 行；注明的除外。命令放在代码块里，可直接复制：

   ```bash
   # P1-01
   grep -n '按下表顺序分组' skills/system-design/references/task-breakdown.md
   grep -n '^### [0-9]\. ' skills/system-design/templates/task-template.md
   grep -rn 'dev-tasks-infra\|dev-tasks-core\|dev-tasks-api' skills | grep -v fixtures
   # P1-02（期望 2）
   grep -c '最小可交付范围' skills/requirements/SKILL.md
   # P1-04
   grep -rn '>3 目标\|按模块拆分' skills
   # P3-01
   grep -rn '高风险\|新增接口\|新增测试\|需确认变更\|记录设计决策变更' skills/sync
   grep -n '/sync' skills/board/SKILL.md skills/board/references/board-protocol.md
   # P3-02
   grep -n 'ledger/state-writers' skills/sync/references/absorb-mode.md skills/sync/references/examples.md
   grep -rn '已完成但未更新\|任务状态更新\|任务状态需更新\|→ 已完成\|台账状态只经' skills/sync
   grep -n '偏差修复路由表' skills/sync/references/health-scoring.md
   grep -n '任务状态按 \[ledger' skills/sync/SKILL.md
   # P3-03
   grep -rn '运行测试（获取实时结果）\|本轮运行通过\|测试命令使用项目配置\|运行测试命令\|| 运行测试 |' skills/sync
   # P3-04
   grep -n 'test\.skip\|test\.todo\|骨架生成' skills/testing-guide/SKILL.md
   grep -rn 'S2/S3\|S4/S6/S7' skills/code-quality
   # P3-05
   test -e skills/testing-guide/templates/traceability-matrix.md && echo LEFT
   grep -rn 'traceability-matrix' skills
   # P3-06（第一条期望 1）
   grep -c 'P1 = `\[Blocker\]`' skills/code-quality/SKILL.md
   grep -n 'critical' skills/dev-flow/SKILL.md
   # P3-07
   grep -rn '重构流程\|风险评估\|重构前必须有测试' skills/code-quality
   # P3-08（card-flow 期望 ≥2，bugfix 期望 1，其余 0）
   grep -c 'bugfix 简单流程' skills/shared/card-flow.md
   grep -c 'card-flow.md#bugfix-简单流程' skills/bugfix/SKILL.md
   grep -n 'should \[\|should <\|npm test\|按任务范围执行 Step' skills/bugfix/SKILL.md
   # P3-09 / P3-11：01 写法规则只在 requirements
   grep -n '^- 仅追加，标注功能版本' skills/feature/SKILL.md
   grep -n 'stub 条目必须标注\|01 已存在 → 增量模式' skills/dev-workflow/references/inline-entry.md
   grep -n '只写该 M 的 01\|= ✅ 已验证' skills/dev-workflow/references/task-orchestration.md
   grep -n '^| 设计完成后、拆任务之前 |.*system-design（拆任务阶段）启动时检查并回填' skills/requirements/references/design-context.md
   grep -rn '标废弃\|变更历史」列\|评审修订(\|在原 F-XXX 下标注\|回填协议\|后续正式化' skills | grep -v '^skills/requirements/'
   grep -n '# 需求文档(inline 最小骨架)\|### `01-requirements.md`' skills/dev-workflow/references/inline-entry.md
   # 下一条期望 1：01 stub 模板已到 requirements（04 模板的 generated_by 留在 inline-entry，不查）
   grep -c '# 需求文档(inline 最小骨架)' skills/requirements/references/incremental-mode.md
   grep -n '目标实现状态\|更新需求文档\|→ 已实现\|→ 已验收\|→ 已满足' skills/sync/SKILL.md skills/sync/references/examples.md
   grep -n '规则兜底\|02 走增量设计\|编号不变/新增续编/删除标废弃\|新增续编\|编号续编/矩阵更新/原始需求登记' skills/board/SKILL.md skills/board/references/board-protocol.md
   grep -n 'inline/upstream-optional.*—(inline)' skills/dev-workflow/references/inline-entry.md
   grep -n '得到用户答复后写入（' skills/requirements/templates/requirements-template.md
   # P3-12
   grep -rn '活跃任务 + 进度\|内联替换「当前状态」\|不新增进度快照\|完成率\|进度信息过时' skills/agent-memory skills/dev-workflow/SKILL.md skills/onboard
   grep -n 'AGENTS.md 状态已更新' skills/system-design/templates/task-template.md
   # P3-13（retrofit 改后仍含「完成率」一词但指向 task list，不在此查）
   grep -rn '完成率\|总体进度\|[0-9]/[0-9]* 完成 (' skills/sync skills/onboard
   # P2-01
   grep -rn '补执行\|由 Agent 执行\|Agent 执行）\|由 Agent 按算法执行\|同款算法\|规则兜底' skills docs/architecture.md
   grep -n '判定以脚本为准）' skills/pipeline/references/realign-scope-health.md
   # P2-01：逐条人工看剩余命中，只允许 Rule 集表两行、算法节标题与 finding 示例、realign-scope-health.md:105/146、health-lint-implementation.md:250 豁免标记，且无「自动」「捕捉」「兜底」类声称
   grep -rn 'adr-only-revision\|pointer-drift' skills docs/architecture.md | grep -v 'pipeline/scripts/' | grep -v '人工审查'
   # P2-10
   grep -n '`__tests__`' skills/shared/constraints.md
   grep -n '胶水允许\|视为改逻辑' skills/dev-workflow/references/verification-flow.md
   ```

2. `git diff --check`。
3. `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`：0 发现。它只查链接的文件路径（`health-lint.py:463-466` 先剥掉 `#` 后的片段），所以新增锚点另逐项对照目标标题：

   | 新链接片段 | 所在文件 | 目标标题（须存在且一字不差） |
   |---|---|---|
   | `requirements/SKILL.md#分段交付` | feature/SKILL.md | `### 分段交付` |
   | `skeleton-examples.md#骨架生成约束` | code-quality/SKILL.md | `## 骨架生成约束` |
   | `case-design.md#追溯矩阵` | testing-guide/SKILL.md | `## 追溯矩阵`（不是代码块里的 `## 3. 追溯矩阵`） |
   | `../SKILL.md#偏差修复路由调度器功能` | sync 的 absorb-mode.md、health-scoring.md | `## 偏差修复路由（调度器功能）` |
   | `run-and-accept.md#运行测试` | sync 的 absorb-mode.md、bugfix/SKILL.md | `## 运行测试` |
   | `card-flow.md#bugfix-简单流程`、`#bugfix-简单流程` | bugfix/SKILL.md、card-flow.md | `## bugfix 简单流程` |
   | `code-quality/SKILL.md#反馈分级` | dev-flow/SKILL.md | `### 反馈分级` |
   | `incremental-mode.md#修订既有条目`、`#inline-条目` | requirements、board-protocol、feature、inline-entry | `## 修订既有条目`、`## inline 条目` |
   | `#回填` | inline-entry.md | `## 回填` |
   | `system-design/SKILL.md#增量设计` | board-protocol.md | `### 增量设计` |
   | `health-lint-implementation.md#designadr-only-revision` | verify/references/consistency.md | `### \`design/adr-only-revision\`` |

4. 所有改到的 SKILL.md ≤ 500 行、正文 ≤ 24000 字节（requirements 增量细则新增约 40 行（含搬来的 stub 模板与回填协议），其余以删减为主）：`for f in skills/*/SKILL.md; do echo "$(wc -l <"$f") $(wc -c <"$f") $f"; done`。
5. 本段不改 `adapters/`、`skills/shared/scripts/` 和任何 `*.py`，不需要跑 `check-python.sh`、`check-adapters.sh`、`test-checks.sh`；实施时若误碰这些路径，补跑。
6. 行为边界抽查（格式检查证明不了行为）：用代表性任务各问一遍 ——「拆这三个 F 的任务」看首张卡是否为端到端最薄路径；「/sync」看是否还会翻任务状态、自己跑测试或改写 01 条目（归档整段移出除外）；「写 T-3 的测试」看是否还会写 `test.skip`；「正式化 T-XX 的 inline 需求」看 dev-workflow 是否按 requirements 的回填规则执行；「/sync」看是否还改写 01 条目状态或正文（归档整段移出除外）。

## 留给实现者

- 表中「→」右边是替换后的原文；行号漂移时按原文定位。
- 实施时发现某条修法跟另一条冲突，或需要新增规则才成立，停下报告，不自行扩展。
- 用户已定四项按表落地；遗留两项不动。
