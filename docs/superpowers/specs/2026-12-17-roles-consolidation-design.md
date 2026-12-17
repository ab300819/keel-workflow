# 角色梳理与主链路收拢（一期）设计稿

> 状态：已批准（2026-12-17），批准后追加防膨胀判据（§8.2a）与目标 6（§8.7），均为用户提出。基点：`main` 826e24b（3.5.3），分支 `refactor/roles`。
> 本稿同时承担原「精简 skill」会话的工作（用户 2026-12-17 决定并入）。

## 1. 为什么

用户原话：

- 「目前 skill 拆的太细，理解和调度需要额外的成本」
- 「能让 skill 在场景中更有针对性，现有的流程太长，我估计这套 keel 本身可能需要消耗不少 token」
- 「本项工作和 skill 精简是配套的，简化流程，明确角色和职责，稳定产出，消除模糊和矛盾的表述，消除子指令」
- 「改名不是必须的」

实测现状：

- 30 个 skill；`init` 主链路依次调度 8 个 skill（verify 两次），只算 SKILL.md 就读入 220 792 字节，不含 references。
- 三个 SKILL.md 超过 agy 24 000 字节上限：dev-workflow 35 557、verify 29 622、pipeline 27 035。
- 用户面子指令：dev-workflow 37 个、pipeline 24 个、verify 16 个（`rg -o -- '--[a-z-]+'` 去重计数）。
- 「检查点」散在三处：requirements 的 AC、test-cases 的用例、dev-tasks 的任务验收标准。
- `feature` 完整模式逐步委托各原子 skill（编排，不算重复）；轻量模式绕过 test-cases / dev-tasks 直接往 03 / 04 追加条目，自带一份用例与任务的格式规则（重复）。

## 2. 目标 / 非目标 / 反目标

**目标**

1. 主链路按角色收拢为 BA / 架构师 / 开发 / QA 四个流程 skill。
2. 角色、产出、谁验收、何时问人写在一处。
3. 消除用户面子指令：阶段与维度由项目状态和用户自然语言决定，拿不准就问。
4. 合并后的每个角色 SKILL.md ≤ 500 行、≤ 24 000 字节。
5. 收拢过程中删掉合并暴露出的重复、模糊和矛盾表述。
6. 简化表述、减少模糊概念、降低理解成本（用户追加）。范围限一期改到的文件：4 个角色 skill、pipeline / feature / bugfix，以及 constraints.md 中本稿改到的节；其余 skill 归二期。

**非目标**

- 改名。只有新合并出的 QA 需要一个名字（见 §4）。
- 辅助类 skill（onboard、codebase-insight、retrofit、compound、insights、backlog、board、agent-memory、code-self-describe、workspace-topology 等）的合并：二期按一期实测再定。
- devdocs 文档文件名与协议字段（`01`~`05`、`04-dev-tasks.md`、`verify-report.md`、`devdocs_id`、keel CLI 的 `--source dev-tasks` 文本等）。改它们属于协议改动。
- dev-workflow / dev-flow 正文：归开发流程会话，本稿只列「需协调」项（§7）。
- `plugin.json` 版本号：由协调会话统一升。

**反目标**（技术上做完也算失败）

- 把旧 SKILL.md 原样搬进 `references/`，SKILL.md 变小、每次读入的总量不变。验收看的是每个场景实际读入的字节，不只看 SKILL.md。
- 合并时顺手发明新概念、新门控或新字段。
- 恢复人设式的 `## 角色` 段。

## 3. 做法选择

| 做法 | 内容 | 结论 |
| --- | --- | --- |
| A. 一次全量合并 | 主链路加辅助类一起合并，30 → 约 12 | 否：和开发流程、并行开发会话冲突最多，出错难回退 |
| B. 不合并，就地精简 | 边界不变，只精简和去子指令 | 否：「拆得太细」「检查点三处」两个根源还在 |
| **C. 分两期** | 一期主链路收拢加去子指令；二期按实测再定辅助类 | **用户选定** |

## 4. 角色划分

**判据**（判断一个 skill 算不算角色）：流程类 skill（在主链路上、有自己的产出）按角色合并；规范类和工具类 skill（没有流程、教怎么写好或调外部工具、被多方引用）保持独立，由角色按需引用。

| 角色 | 流程 skill | 吸收 | 产出 | 引用的规范 / 工具 |
| --- | --- | --- | --- | --- |
| BA | `requirements` | 不变 | 01：F / REQ / AC | — |
| 架构师 | `system-design` | `dev-tasks` | 02 设计；04 任务（修改点 = 任务与文件，检查点 = 任务级验收） | workspace-topology |
| 开发 | `dev-workflow` | 不变（需协调） | 代码、完成门证明 | testing-guide、code-quality、adversarial-review |
| QA | `verify`（沿用名） | `test-cases`、`test-run` | 03 用例、05 测试报告、verify-report、readiness-report（进入开发的放行证据） | testing-guide、adversarial-review |
| 编排 | `pipeline`、`feature`、`bugfix` | 不变 | 选择角色顺序，归一化档位 | — |

- **架构师吸收 dev-tasks 的理由**：任务直接从设计推出，合并后少一个 skill、少一份重复的前置说明与描述。交接次数不减：编码任务要引用 03 已定义的测试编号，所以顺序仍是 **架构师出 02 → QA 出 03 → 架构师出 04 → QA 出 readiness-report**，架构师被调两次（设计 / 拆任务两个阶段）。verify 的「设计 ↔ 任务一致性」（D4）**保留**，移到 verify 的 consistency：02 和 04 同出一方后更需要独立核对（生产方不自证）。
- **QA 吸收 verify 的理由**：verify 的四个维度都是拿证据验收；生产方不能给自己验收。
- **QA 名字**（用户定）：沿用 `verify`。已安装的 `/keel:verify` 不失效，约 104 个文件的引用不动；只有 test-cases / test-run 的引用要改。
- **开发中的测试与验证**：前置验证、独立审查、任务完成后的受影响测试三者的触发时点与按档义务**不变**（真源 `constraints.md` § review_profile 四档、dev-workflow S9 / 单任务完成后测试），本稿只改调用形式：
  - S9 前置验证（现 `/verify --impl`，fast 档不跑）：仍调 verify，阶段写进握手 `task`，不新增调度。
  - 任务完成后的受影响测试与追溯校验（现 `/test-run --affected` / `--trace`）：由开发直接执行，规则（选测试、回退全量、`trace_pending`）搬进 verify 的 `references/run-and-accept.md`，dev-workflow 链接这份 reference 照做，**不派发 QA**。
  - 红绿循环（S4/S5）由开发直接跑项目测试命令。
- **`--review-drain`**（清算 `review_pending`）是延后的独立审查，归 QA。
- 现有三个 `## 角色` 段（adversarial-review、system-design、requirements）删除；职责由 §5 的角色表和各 skill 开头的产出说明表达。

### 合并后的结构

```text
skills/system-design/
  SKILL.md                 职责、阶段判断（设计 / 拆任务）、确认点、证据（≤24 KB）
  references/task-breakdown.md   原 dev-tasks 的任务分层、依赖、模板说明
  templates/task-template.md     原 dev-tasks/templates（整体搬迁）
skills/verify/
  SKILL.md                 职责、阶段判断、每个阶段要交的证据、何时问人（≤24 KB）
  references/case-design.md      原 test-cases
  references/run-and-accept.md   原 test-run + verify --impl/--ui
  references/consistency.md      原 verify --docs/--readiness/--schema-drift
  templates/                     原 test-cases、verify、test-run（05 test-report-template.md）的模板
```

被吸收的 `dev-tasks`、`test-cases`、`test-run` 目录删除（内容 `git mv` 进吸收方后精简，保留历史）。**不留转发空壳**（用户定）：合入顺序由协调会话安排。

## 5. 分工与验收的真源

新增到 `skills/shared/constraints.md` §3 一张角色表（满足准入三条：消费方是 pipeline / feature / bugfix / 四个角色；不属于单一 skill；bump 其 `spec_version`）。表只写：

| 列 | 内容 |
| --- | --- |
| 角色 | BA / 架构师 / 开发 / QA |
| 流程 skill | 见 §4 |
| 产出 | 文件与编号 |
| 谁验收 | 生产方不自证：QA 或工具（完成门、health-lint）重算；**需求意图是否正确只能由用户确认** |
| 必须问用户的点 | 引用 §5 用户确认规则，不复述 |

- 「谁判档」已有真源 `task/intent-normalization`（编排层判），不重写，只在表头引用。
- 各角色 SKILL.md 只留指向这张表的链接和本角色自己的动作，不复述。

## 5a. 台账写权限收口（用户定：扩用「台账会话」）

- 现状：10 个 skill 经 keel CLI 写台账（sync 6、dev-workflow 5、feature、dev-tasks、agent-memory、retrofit、backlog、pipeline、verify 等）；字段与取值由工具校验，**谁可以做哪次状态迁移**无约束。
- 已有真源：`constraints.md` 的 `parallel/roles`（台账会话唯一写台账与 `docs/devdocs/`；worktree 内写台账由工具拒绝）。
- 改动：把 `parallel/roles` 拆成两条，只扩其中的台账部分：
  - **按字段性质划分，不按命令列举**：任务**定义**（建卡取号、标题、依赖、来源等描述「这张卡是什么」的字段）**不收口**，谁写按各 skill 现行规则（架构师 / feature 轻量模式 / bugfix 建卡，dev-workflow 开发中用 `--derived-from` 建派生卡等），含 `task add` 与只改定义字段的 `task set`（如 `--depends`）；任务**状态**（status、commits、review / ext_review_state 等描述「这张卡走到哪」的字段，以及 archive、backlog 状态、`migrate`）收口，见下条。
  - **状态写权（扩为「始终」）**：只由两方执行：①**顶层会话**（用户直接对话的会话，不论它跑的是编排 skill 还是单个角色）；②**驱动 dev-workflow 的会话**，限它这一批任务（含它中途调起 verify 清审后、要把上游任务从 `review_pending` 转为 `已完成` 的写回），范围就是 dev-workflow 现行规定的全部开发期台账写入（`task set` / `task commit`，含测试提交、注错记录等，以 dev-workflow §任务台账为准，本稿不逐项列举），因为这些写入必须和提交交错进行，等返回摘要再写就晚了；pipeline 现在用 Task 委托 dev-workflow（pipeline/SKILL.md:266），所以这一方常常不是顶层会话。其余被委托的角色子代理（BA、架构师、QA、sync 等）不执行，把要做的迁移写进 yaml-summary-v1 的 `summary.details`，**交回派它的会话**；派它的会话自己也无权写时继续往上交，直到①或②落账（例如 dev-workflow 中途调 verify 清审，结论交回 dev-workflow 驱动会话落账后再续跑）；dev-workflow 内部再派出的 Test / Impl 子代理同样不写。
  - **文档写权不变**：各角色照旧在 `allowed_paths` 内写自己的 `docs/devdocs/` 产物（BA 写 01、QA 写 03 等）。`parallel/roles` 里「台账会话唯一写 `docs/devdocs/`」只在有 worktree 并行时成立，保持原适用范围。
- 各 skill 正文里写状态字段的句子，改为一个指向本节的链接（「状态改动按 constraints.md § 台账写权：无权时交回派你的会话」），不在各 skill 复述接收方；该 skill 在有权会话里运行时照常直接写。
- 工具层不改：同目录子代理无法被工具区分，这一条靠规格；worktree 那一层的工具拦截照旧。
- 需协调：`parallel/roles` 这一节并行开发会话可能在改（§7）。

## 6. 消除子指令

- **规则改动**：`task/intent-normalization` 现在明确把阶段 / 维度参数（`--impl` / `--docs` / `--readiness` / `--ui` / `--ut`）排除在外，说它们是「动词」，可以作为用户面入口。本稿推翻这一条：四个角色 skill 不再有用户面的阶段 / 维度 flag；阶段由 devdocs 状态（有无 01/02/03/04、有无代码提交、任务台账状态）和用户原话决定，判断写出依据，拿不准按 `confirm/route-proposal` 提议后由用户裁定。
- **内部调用同样不用 flag**：编排层与 dev-workflow 调角色时，阶段写在握手 `task` 字段（如「对 T-03 做任务级验收」），不传 `--impl` / `--affected` 之类参数。范围包括 sync、insights、system-design 等现有带 flag 的调用方。
- **保留的**：keel CLI 子命令（`keel task add` 等，是工具不是 skill 指令）；`task/normalized-intent-shape` 的握手字段；pipeline 的场景名（init / feature / bugfix / close / realign 等）作为内部路由名保留，用户用自然语言即可触发，用户面文档不再把它们写成必须输入的语法。
- **realign**：各角色不再暴露 `--realign`；pipeline 的 realign 场景通过握手 `task` 字段要求角色做回扫，回扫细则留在各角色 `references/realign.md`。
- 范围：requirements、system-design（含原 dev-tasks）、verify、pipeline、feature、bugfix 的用户面 flag。dev-workflow 的 37 个归开发流程会话（§7）。

## 7. 需协调（不在本分支改）

| 对方会话 | 文件 | 要它做的事 |
| --- | --- | --- |
| 开发流程（dev-flow-opt） | `skills/dev-workflow/**`（引用 test-run 4 个文件、verify 9 处、dev-tasks） | 受影响测试与追溯校验改为链接 verify 的 `run-and-accept.md` 由开发自己跑；S9 前置验证调用改握手 `task` 写阶段；台账写入按 §5a：驱动 dev-workflow 的会话照现行规定写它执行中任务的台账，Test / Impl 子代理不写；拆任务引用改 `system-design` |
| 开发流程 | `skills/dev-flow/SKILL.md`（引用 requirements 2 处、testing-guide） | 核对引用名，预计无需改动 |
| 开发流程 | dev-workflow 用户面子指令 37 个 | 按 §6 同一规则收拢 |
| 并行开发（parallel-dev） | 任何引用 dev-tasks / test-cases / test-run 的新增内容 | 合并前改用 system-design / verify |
| 并行开发（parallel-dev） | `constraints.md` `parallel/roles` | 本稿 §5a 把它扩为「始终」，两边改同一节，合入时对齐 |

本分支在被吸收 skill 删除后，dev-workflow 内的旧名引用会暂时悬空；合并顺序由协调会话决定（建议本分支在开发流程会话之后合入，或两边同一轮合入）。

## 8. 完成证明（可复算）

1. `wc -c` / `wc -l`：requirements、system-design、verify、pipeline、feature、bugfix 的 SKILL.md 均 ≤ 24 000 字节、≤ 500 行；health-lint `skill/size-cap` 通过。
2. 场景读入量（必读字节估算，静态推演，非真实运行）：对 §8.6 的三个代表请求，前后各按规格逐步推演一次，列出**这个请求会打开的全部文件**（SKILL.md、该请求实际走到的 reference，含标「按需读」但该请求会触发的、`constraints.md` 等）和**委托次数**，算总字节，写进附录。**不设百分比目标**，如实报告。system-design 并入 dev-tasks 后若不删「需要判断才能删的规则」就压不到 24 000 字节，列出这些规则问用户，不自行裁。
2a. **防膨胀**（用户追加，硬判据）：合并后每个阶段**单独调用**的读入量（SKILL.md + 该阶段必读的 reference）不超过合并前对应 skill 的读入量。对比组：设计 ≤ 原 system-design；拆任务 ≤ 原 dev-tasks；用例设计 ≤ 原 test-cases；运行测试 ≤ 原 test-run；验收、一致性检查等 ≤ 原 verify 对应维度。合并前的读入量在动手前测定并提交（冻结基线），每个文件写明为何算必读。超了就继续删，或把该阶段从合并里拆回；删不动的规则列出来问用户。
3. 悬空引用：`rg -nw 'dev-tasks|test-cases|test-run' skills adapters README.md docs/workflows.md docs/architecture.md`，命中逐条列进附录并各写一句理由。**通过条件只有一条：除 §7 需协调文件外，没有任何命中是把已删 skill 当作 skill 来调用、委托或链接**（`/dev-tasks`、`Task: /test-cases`、`../test-run/…` 之类）；devdocs 文件名、keel 协议值（如 `source` 默认值 `"dev-tasks"`）、历史设计稿等写明理由即可。
4. 子指令：跑下面两条扫描，命中逐条列进附录并各写一句理由。**通过条件只有一条：除 §7 列出的需协调文件外，没有任何命中属于「用户或调用方仍要向 requirements / system-design / verify / pipeline / feature / bugfix 传阶段或维度参数」**；§7 文件里的命中在本分支只列出不判失败，零命中在与开发流程会话的合并点由协调会话复跑同一扫描验收；其余命中（§6 保留项、git / npm / keel CLI 参数、二期辅助 skill 调用、检查器自测夹具、需协调文件等）写明理由即可，不预设封闭类别。
   - 调用形式：`rg -n -- '/(requirements|system-design|verify|pipeline|feature|bugfix|dev-tasks|test-cases|test-run)\b[^\n]*--[a-z]' skills README.md docs/workflows.md docs/architecture.md`（覆盖 sync、insights 等全部调用方）；
   - 独立出现的参数：`rg -n -- '--[a-z][a-z-]*' skills/{requirements,system-design,verify,pipeline,feature,bugfix}`（不要求反引号，覆盖参数表、语法块、标题）。
5. `git diff --check`；`bash scripts/check-python.sh`（若动了 health-lint）；`bash scripts/check-adapters.sh`；`bash skills/shared/scripts/checks/test-checks.sh`；各 `adapters/<client>/test.*`。
6. 行为：用三个代表性请求（新项目 init、已有项目加小功能、复杂 bug），用户只说自然语言、不带任何 flag，逐步读路由，写出每一步调哪个角色、进哪个阶段、读哪份 reference、在哪停下问人、产出哪些编号与放行证据（01→02→03→04→readiness-report 的编号引用是否闭合）；记录在附录。这只是读规格推演，不是真实项目运行。

- feature 轻量模式：不再自带用例与任务格式，改为链接 verify / system-design 的模板（跨 skill 链接现已存在，如 feature → requirements/references），不委托整个角色。

7. **表述**（目标 6）：对 §2 目标 6 范围内的每个 SKILL.md，合并前后各列一份「术语清单」：正文里出现的自造术语和非通用缩写（如 ceremony、质量地板、Sprint Contract、review_profile 档名等），每个标明去向——删除 / 换成大白话 / 保留（写明唯一定义处，且从使用处一跳可达）。通过条件：清单里没有「保留但无定义」或「同一概念两个名字」的项；再按 `skills/doc-organization` 的指导审一遍，问题逐条列进附录。术语数量的增减如实报告，不设目标。

## 9. 留给实现者

- 合并时逐条判断旧规则是保留、合并还是删除；删除依据写进提交说明。
- 各 reference 的具体切分可以调整，只要满足 §8.1 和 §8.2。
- 发现被吸收 skill 之间互相矛盾的表述：以现行工具行为（keel CLI、health-lint、donegate）为准；工具不覆盖的，列出来问用户，不自己裁。

## 10. 二期（不在本稿范围）

按 §8.2 的实测结果，决定辅助类 skill 是否合并、按什么主题合并。
