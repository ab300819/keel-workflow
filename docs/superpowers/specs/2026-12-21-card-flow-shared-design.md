# 共用单卡流程（dev-workflow × dev-flow）设计稿

日期：2026-12-21　分支：`refactor/dev-flow-opt`（与 dev-workflow 精简同分支，一起合并）
前置：[dev-workflow 精简设计稿](2026-12-21-dev-workflow-lean-design.md)（一卡一上下文、按 F 集中审查、外审异种模型）已实施。

## 1. 意图

dev-workflow 已改为「一卡一上下文 + 按组集中审查」，dev-flow 还停在旧模型：`--strict-tdd` 双子代理、每项一次 fresh-context 审查、测试冻结只靠模型自查。用户此前裁定「不合并两个 skill，让两者共用单卡流程」。本轮把单卡做法写成一份两边共用的文件，并让 dev-flow 的审查节奏与 dev-workflow 对齐。

## 2. 目标 / 非目标 / 反目标

- 目标：
  - 单卡做法只写一处，两个 skill 都链接它。
  - dev-flow 删双子代理；审查改为整份输入做完后审一次。
  - dev-flow 的测试冻结有可复核的 git 证据。
- 非目标：
  - 不合并两个 skill。
  - 不给 keel 工具加不依赖台账的检查命令。
  - 不改 dev-workflow 的行为（只搬文字），不升 `devflow.v7`。
  - 不改 constraints.md 的规则。
- 反目标（技术上能跑通也算失败）：
  - 共享文件里出现 keel 专有概念（台账、01/03、`task commit`、`audit/<id>/`），dev-flow 读它时还得自己替换概念。
  - dev-workflow 的 SKILL.md 因外链变得读不懂一张卡怎么做。
  - dev-flow 因此依赖 keel 文档体系。

## 3. 用户已定的决定

| 决定 | 内容 |
|---|---|
| 共用方式 | 抽成共享文件 `skills/shared/card-flow.md`（方案 A） |
| dev-flow 审查单位 | 一次输入（一份计划文档或一个任务 / issue）算一组，所有项做完后审一次 |
| dev-flow 测试冻结 | 用 git 自己查（无 keel 工具），命令与输出贴进交付报告；比较范围见 5.3 |
| dev-flow 提交 | 每项都在本地提交 Commit T 与 Commit 1，从不推送；删 `--no-commit`（单 issue 由默认不提交改为提交，是有意的行为变化） |
| dev-flow 契约批准 | 多项计划开工前一次写好所有项的契约，用户批一次，之后一路做到集中审查 |

## 4. 方案比较（用户选 A）

| 方案 | 得失 |
|---|---|
| **A. 共享文件 `skills/shared/card-flow.md`** | 一处真源、措辞中性；dev-workflow 做卡要多读约 3KB |
| B. dev-flow 直接链接 dev-workflow 的「做一张卡」 | 改动最小；dev-flow 每次读约 16KB keel 内容，还要自己换概念 |
| C. 写进 constraints.md | 每次委托都要重读整份 constraints.md，token 成本最大，否掉 |

## 5. 设计

### 5.1 `skills/shared/card-flow.md`（新文件，中性措辞）

内容即现 dev-workflow「做一张卡」中与 keel 无关的部分，用「宿主 skill」指代调用方：

1. 读卡：任务、验收依据（由宿主定义来源）、相关代码。
2. 写测试：断言来自验收依据；行为卡新测试在旧代码上失败且不引入基线外新失败；表征测试与纯搬移应全绿；骨架只到能编译。
3. Commit T：只含测试与骨架。
4. 实现与重构：跑到绿，`skipped/todo = 0`；Commit T 后 ⛔ 不改测试，怀疑测试有错 → 停下问用户。
5. 注错一次：临时引入一处错误，确认至少一条本卡测试变红，还原复绿；记录位置与变红的测试名（记录落点由宿主定义）。
6. 取证：逐条验收依据给可定位证据；对照声称与实际 diff；跑受影响测试。
7. Commit 1。

另含四段：无可测行为的卡（改动前后各跑一次命令取证 + 免测理由，理由落点由宿主定义）、断点续做（看 git：无 Commit T → 第 2 步；有 T 无 1 → 第 4 步；都有 → 第 6 步）、提交条件（Commit T 新测试按预期失败且无基线外新失败；Commit 1 测试全过）、子代理只用于（多卡时每卡一个、读大输出、集中审查）。

**宿主差异由各自 SKILL.md 写**，card-flow.md 开头列出宿主必须定义的四个插槽：验收依据来源、提交登记方式、注错记录与免测理由落点、测试冻结的检查方式。

准入：它是真跨 skill（两个使用方）、不属于任何单一 skill，按 constraints.md 开头的准入规则进共享层；但它不是协议条款，放独立文件不进 constraints.md，constraints.md 不升 `spec_version`。

### 5.2 dev-workflow 侧

- SKILL.md「做一张卡」节改为：链接 card-flow.md + 四个插槽的 keel 取值，即：
  - 验收依据 = 01 AC + 03 用例 + 轻量入口契约。
  - 登记 = `task commit`。
  - 注错记录 = `audit/<id>/`，免测理由 = `--test-exempt-reason`。
  - 冻结 = 完成门。
- 保留在 dev-workflow 的内容：
  - 依赖状态处理与升档。
  - 失效任务卡。
  - 拆仓提交。
  - 无可测行为卡的判定条件（`⚪ 不适用`、制品型 AC）。
- 断点续做里「台账登记」作为 git 之外的第二依据，留在 dev-workflow。
- 停点表的「提交」行改为链接 card-flow.md 的提交条件。
- executor-mode.md 中指向「做一张卡」的链接保持有效（锚点不变）。
- 行为不变，不升 `devflow.v7`。

### 5.3 dev-flow 侧

- 保留：
  - 输入定位。
  - Execution Contract 与 Contract Gate（唯一默认人工批准点）。多项计划时开工前为所有项各写一份契约，一次 AskUserQuestion 批完；headless / 已授权免确认时规则不变。
  - 模糊任务处理与 `--explore`。
  - 提交规范与交付报告。
  - 生态边界。
- 删：
  - 「执行模型」节（单 Agent 两 Pass / 物理双子 Agent）。
  - `--strict-tdd`、`--no-commit`；提交规范里「用户要求提交时才提交」改为每项必提交（本地，绝不推送）。
  - Gate 2 正文与 Gate 3a 中与 card-flow 重复的条目。
  - 批量模式「每项独立走完三门控，不做批末统一审查」。
- 做每一项 → card-flow.md，插槽取值：
  - 验收依据 = 契约 `expected_behavior`。
  - 登记：无台账，提交 sha 记进交付报告。
  - 注错记录与免测理由：写进交付报告；免测理由即契约 `evidence_plan` 里声明的降级原因。
  - 冻结：`git diff <Commit T> <Commit 1> -- <该项 Commit T 里的测试文件>`，输出为空，命令与输出贴进交付报告。比到本项 Commit 1 而不是 HEAD，与 dev-workflow 完成门「看本卡自己的提交范围」一致，后续项或修复改前面的测试不会被误判。（我的决定）
  - 原 Gate 3a 的逐项条目（声称 vs diff、每条行为有证据、后置测试）并入 card-flow 第 6 步；降级证据的豁免规则并入 card-flow「无可测行为的卡」，dev-flow 取值为契约 `evidence_plan`。dev-flow 剩三道门：Contract Gate、单卡流程、集中审查。（我的决定）
  - 断点续做：仍以计划文档勾选为准，每项 Commit 1 后勾选（审查未过不撤勾，修复以新提交追加）；开工前 HEAD 写进 `$(git rev-parse --git-path dev-flow/start)`，不改计划文档、不进提交。单任务输入无勾选，按 card-flow 的 git 判定。（我的决定）
- 集中审查（替代每项 fresh-context 审查）：
  - 整份输入的所有项提交后做一次。
  - 材料：本次输入的提交区间 `<起点 sha>..HEAD`（起点 = 开工前 HEAD）。
  - 契约审查：一个新上下文子代理校验 diff ↔ 各项契约 ↔ 证据，范围同原 3b，含核对每项的冻结输出。
  - 外审：契约 `risk_flags` 含 `auth/data-loss/schema/public-api` 或传 `--audit` 时，追加一次异种模型外审，经 `/adversarial-review`，审查方与宿主不同模型族。结论写进交付报告，不落 keel L2 文件。
  - Blocker → 修复后复审；第二轮仍有 Blocker → 停下交用户。
  - 契约外发现进 deferred，规则不变。
- 交付报告「Verify」改为：每项的冻结检查输出与注错记录，加一行集中审查结论（含外审方及其模型，如有）。
- 风险标记原本触发双子代理，现在改为触发外审。

### 5.4 连带文字

- README.md:90/:104/:130 与 docs/workflows.md 中「fresh-context 审查」「三道质量门控」的描述按新做法改一句。
- constraints.md:401 提到 dev-flow 的适用范围不变。

## 6. 约束

- dev-workflow SKILL.md ≤ 500 行、正文 ≤ 24000 字节；dev-flow 同。
- 共享文件不写 keel 编号与 keel 命令。
- 一条规则只写一处：card-flow.md 写过的条目，两个 SKILL.md 不再复述。
- 外审异种模型的选择规则以 adversarial-review 为唯一真源，dev-flow 只链接。
- 不升 plugin.json 版本，不 push，不合并 main。

## 7. 留给实施者

- card-flow.md 的具体措辞和小节标题（锚点要稳定，两边链接）。
- dev-workflow「做一张卡」节保留多少概述，以不读 card-flow 也能看懂流程骨架为准。
- dev-flow 交付报告模板的具体排版。

## 8. 验证

- `git diff --check`。
- health-lint（`--skills-dir skills`）blocker 为 0。
- 锚点检查：除分支前已有的 10 处外，没有新的坏链接。
- `rg` 确认 dev-flow 中不再出现 `strict-tdd|Test Agent|Impl Agent|Test Pass|Impl Pass`。
- 用一个代表性任务各走一遍两边的文字（dev-flow 单 issue、dev-flow 三项计划、dev-workflow 单卡），核对触发、执行与停止边界。
