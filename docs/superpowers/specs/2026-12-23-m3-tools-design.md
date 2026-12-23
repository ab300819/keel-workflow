# M3：确定性规则交给工具保证

> 状态：草稿（2026-12-23）。上游：三原则复查 M1/M2/M3 的第 3 个里程碑（原则 2「确定的逻辑和规则使用工具保证，而不是依赖模型解释执行」）。条目来源是复查清单 merged.json 中标「M3 交工具」的条目、用户逐项移入的暂缓条目，以及用户在设计中途追加的「文档体积与新建统一管理」（下称 P-SIZE）。

## 1. 意图

规格里有十余处让模型手算的确定性规则：分配编号、依赖排序、组审查是否齐、spec_version 比对、追溯覆盖等。另有几处同一判据被几个 skill 各写一遍。模型算错不会被当场拦下，几份复述之间也会慢慢走样。M3 把这些计算交给已有的两个工具（`keel` 与 `health-lint`），规格只写「跑哪条命令、结果交给谁、被拦了怎么办」，复述收回到一处。

M3 结束后，三原则复查的改动基本收尾。以下内容不在 M3，并入 M4 另起设计：并行需求、P2-09（worktree 执行者预检）、**台账结构化**（01 的编号登记、03 追溯矩阵、04 的关联需求、needs review 改为结构化记录），以及依赖结构化的**追溯检查 P2-04 + P3-14**。追溯检查在结构化之后是直接查询，在 M3 先为 md 表格写解析器会白做（用户 2026-12-23 定）。

## 2. 目标 / 非目标 / 反目标

**目标**
- M3 范围内每一项的计算都由工具输出，规格中对应的配方、伪代码和判据复述删到只剩命令与处置。
- 「spec_version 是否落后」只有一处判定（工具），其余引用方都改成链接或调用该工具。
- devdocs 文件的结构、体积、新建统一在一处登记，由工具强制，规格不再各写阈值。

**非目标**
- 不新增流程或文档类型，不改台账以外的数据格式（P2-14 的一个可选字段除外）。台账结构化归 M4。
- 不处理 INS 转化、状态落后、变更来源失效这几项审计检查，它们不在 M3 范围内，仍由模型判断。
- SessionStart hook 不加漂移提示。它的体积提示只随阈值常量变（见 P-SIZE），另加一行「提交钩子需重装」提示（见 P2-12）。
- run-and-accept B3「按测试名匹配」的判据不动：它是运行后的另一个判据，不是文档矩阵覆盖。

**反目标**（做成这样就算失败，哪怕功能能跑）
- 工具做完了，规格里的旧配方或旧伪代码还留着，形成第二份真源。
- 只报不拦的检查升成了阻断，例如编号检查拦住提交。（P-SIZE 是用户明确要求的强制，不在此列。）
- 为了让工具好写，要求用户项目改文档写法。工具必须读现有模板格式；读不到时报「无法解析」，不能猜。

## 3. 约束

- 外科式修改。一条规则只写一处：先收回真源，再删副本。
- `keel`（`skills/shared/scripts/keel.py` + `keellib/`）是台账写入口，受 mypy --strict 约束。`health-lint`（`skills/pipeline/scripts/health-lint.py`）是文档扫描器，不在 mypy 范围内。分工是台账与门归 keel、文档扫描与报告归 health-lint。health-lint 已单向依赖 keellib（`health-lint.py:29` import `keellib.gates`）；M3 沿用这个方向：两边都要的判据（布局清单解析、分册是否进索引、体积常量）放 keellib，health-lint 调用，keellib 不反向依赖 health-lint。
- health-lint 只有 blocker / warning 两档。M3 新增的都是查询或报告，不新增 blocker。唯一的例外是 P2-06 的 `--skills-dir` 规则，它只检查本仓 skill 库。
- python3 ≥ 3.9。改 `*.py` 后要跑 `bash scripts/check-python.sh`。改 keel、hook 或 checks 后，还要跑 `check-adapters.sh`、`test-checks.sh` 和各端的 `adapters/<c>/test.*`。
- 每段升一次插件版本（两份 manifest），从 3.16.0 起依次为 3.17.0 / 3.18.0 / 3.19.0。改动 `constraints.md` 的段，同时升它的 `spec_version`（v31 → v32 …）。
- SKILL.md ≤ 500 行，正文 ≤ 24000 字节。

## 4. 走法

| 走法 | 做法 | 取舍 |
| --- | --- | --- |
| **A（用户选定）** | 一份设计，分 3 段实施，每段单独提交、升版本、过一次 Codex 差异审查 | 只批一次设计；每段差异小，审得动 |
| B | 每组一份设计 | 要批 4 次、审 4 轮；某组被否时不拖累其他组 |
| C | 一份设计，一次实施 | 差异过大，审不透 |

分段按工具划分：段 1 是 keel 台账命令，段 2 是 health-lint 的查询，段 3 是提交钩子、门和文字。与用户选走法时看到的分组相比：P2-02 从段 1 挪到段 2，因为下一个编号要扫文档，归 health-lint（我的决定）；P2-04 + P3-14 移出 M3；P-SIZE 加入段 3。

## 5. 用户已定的部分

- 走法 A。
- P2-14：「已失效」标记**挪进台账**，作为任务字段 `superseded_by`，由 keel 写入并在进入「进行中」时拦截。不再新写 04 文档的解析器。
- P2-12：**提交前检查**。pre-commit 查暂存的新增代码行，新装 commit-msg 钩子查提交信息，命中只警告。只覆盖装了 keel 钩子的仓（inline 布局）；shell / linked 的代码子仓照旧靠规格文字。
- P2-04 + P3-14 追溯检查移到 M4，随台账结构化一起做。
- P-SIZE：规则收在一处统一管理，**要强制**；文件结构、体积、新建统一登记。体积目标 32 KiB，「不钉死，上下浮动 20%」。

## 6. 设计

### 段 1：keel 台账命令（3.17.0）

**P2-03 依赖：写入时拒环 + `task list --plan`**
- 一个查环函数，三个调用范围（Codex R1 #5）：
  - **写入**：只在 `task set --depends` 改了依赖时，拒绝**经过本卡**的环；其他写入（登记提交、改状态）不查环，存量环不会挡住无关卡。`task add` 时新卡没有入边，不可能成环。被拦时报出环路路径（如 `T-3 → T-5 → T-3`），退出码沿用 schema 校验失败的码。
  - **计划**：`--plan` 只查所请求的闭包。
  - **全图**：新增 `keel task list --cycles`，查全部卡（含已完成、已归档），有环时逐条报路径、退出码 1，供 verify D3 用。
- 新增 `keel task list --plan [T 指定符…]`：
  - 指定符只收 T 编号、范围 `T-1~T-5` 和逗号列表。不带指定符时，取全部「待开发 / 进行中」的卡。
  - 输出依赖闭包按拓扑序排好的队列。每行给出编号、状态，以及它是「本批目标」还是「自动补入的前置依赖」。
  - 状态已在 `READY_DEP_STATES` 里的依赖，视为已解开，不入队。
  - 「进行中」的依赖照常入队，但加标注，由规格决定要不要问用户。
  - 闭包里有环时报错并给出路径。
  - 队列里有带 `superseded_by` 的卡时，退出码 1 并报出卡号与编号（见 P2-14）。
- F / REQ 指定符仍由模型先读 04 换算成 T 编号，再调 `--plan`（我的决定：关联需求不在台账里，为它写 04 解析器不划算）。
- 规格收口：
  - `task-orchestration.md` §2 的拓扑伪代码和错误处理表，缩成这条命令加停点规则。
  - §1.5 分段仍由模型按 01 的 F → M 映射来做。
  - verify 开发就绪 D3 改为「跑 `keel task list --cycles`，报环即 D3 不过」。
  - `dev-workflow/SKILL.md:78` 的复述改为链接。

**P2-08 `keel task groups`**
- 输出每个 batch 的以下内容：
  - 参审成员：同 batch 中不含 `review_profile=move` 的卡，与 `group_diff` 收入审查材料的卡**完全相同**（含已归档的卡，它们算已提交）；成员选择抽成一个函数，`groups` 与 `group_diff` 共用（Codex R1 #6）；
  - 各状态计数；
  - 未提交卡号：成员中状态为「待开发 / 进行中」的；
  - `ready`：没有未提交卡，且至少有一张 `review_pending`。比现行触发条件（`verification-flow.md:9` 只要求「没有待开发/进行中」）多一条「有可审的卡」：全是已完成的组没有可审内容（我的决定）。
- 加 `--status review_pending` 时，只列含 review_pending 的组。
- 「本次调用内已审过的组不重复审」是会话状态，留在规格里。
- 规格收口：
  - `verification-flow.md` 的「§触发」「§集中清审」里的筛选文字，换成这条命令。
  - `dev-workflow/SKILL.md` 的「审查组」节、第 5 步、摘要 `groups` 字段，以及 `verify/SKILL.md` 的清审描述，都改为引用这条命令，不再复述判据。

**P2-14 `superseded_by` 进台账**
- 任务 schema 新增可选字段 `superseded_by`（字符串，`ADR-…` 或 `T-…`），用 `keel task set --superseded-by <编号>` 写入。
- 拦截点覆盖首次执行与续做（Codex R1 #1）：
  - `set_fields` 在 status 变为「进行中」时检查；
  - `task list --plan` 的队列含失效卡时报错。dev-workflow 的**每次执行**（单卡或批量、首次或续做）在分流前都先对选中的卡跑一次 `--plan`，单卡续做也不例外，所以这是所有路径的共同入口（Codex R2 #1；不再依赖 `task commit`）。
  - 两处报出编号和 (a)/(b) 两条出路，出路文字从 dev-workflow 原文搬入错误信息，只写一份常量。
- 04 生成区的标题单元格加前缀 `⚠️ 已失效（<编号>）`，人在 04 里也能看到。
- 字段是可选的，模板的必填结构没变，所以不升 `tasks.v3`。理由见 `realign/bump-required-structure`。
- 生产方改为跑命令：
  - `system-design/templates/task-template.md` 的「可选字段 superseded_by」节，改为「用 `keel task set --superseded-by` 标记」，属性表行删除；
  - `incremental-design.md:189,230` 同步改。
- 存量：04 属性表里已手写的 `superseded_by`，不做批量迁移，沿用 realign 中「⛔ 不批量扫存量任务卡」的规则。执行一张卡前本来就要读它的定义块；dev-workflow 的执行入口顺序定为：**驱动会话**读选中卡的定义块 → 有旧写法的 `superseded_by` 行时先 `keel task set --superseded-by` 转录进台账 → 对选中的卡跑 `--plan`（遇错即停）→ 再进续做分流或派单。转录由驱动会话做，被派执行者不写台账；这样旧标记也在分流前被拦（Codex R3 #1）。system-design 的 Migration Matrix 加一条 additive 项：「回扫命中失效卡时改用命令标记」。
- 规格收口：`dev-workflow/SKILL.md:35-47` 整节缩成「被工具拒时按错误信息里的 (a)/(b) 处理」加上一条旧写法转录句。
- ⚠️ backlog 条目已有同名字段 `superseded_by`，含义不同，两者互不影响。

**P2-11 批量检查点瘦身（纯文字）**
- 检查点只保留台账里没有的字段：`batch_id`、`mode`、`normalized_intent`、本批目标指定符、`current_milestone`、`resume_hint`。
- 删除 `completed`、`remaining`、`total_tasks`、`current`、`commit1`，删除「每 3 卡写进度摘要」，删除旧断点字段对照表。
- 续做时用 `task list --plan <目标指定符>` 现算进度。
- 旧格式检查点（有 `current`/`remaining`、没有目标指定符）：续做时以 `current` + `remaining` 去重后作为目标指定符，沿用原授权与 mode（旧值 `mode: "--headless"` 按现行映射视为 unattended），下一次写检查点时换成新格式（Codex R1 #7）。这一句写在 task-orchestration 的检查点节里，**长期保留**：暂停跨版本的批次可能一直留着旧文件（Codex R2 #4）。
- 路径常量 `tasks.BATCH_CHECKPOINT` 不变。

### 段 2：health-lint 项目侧（3.18.0）

两项都是**查询或报告**，不是 lint 规则：消费方要的是编号、总数和各状态，不是一条条 finding。所以不进 baseline，不改 SessionStart 的 hook 过滤，也不动「三处规则计数」（我的决定）。`health-lint-implementation.md` 新增一节「查询模式」来说明它们。

**P2-02 `--next-id <前缀,…> --target <根>`**
- 文件集复用 `collect_files`（含 archive/），去掉代码块，同时统计**所有出现处**（定义和引用都算）的整词编号的最大数值，输出每个前缀的 `最大号` 和 `下一个号`。
- 这样已被引用但还没定义的号不会被复用。这是我的决定：比「只看定义行」保守。
- 前缀可以是任意 `[A-Z][A-Za-z0-9]*`，不限白名单，D-XX、E2E 都能用（现有 `E2E-009` 应得下一号 10）。
- 字母后缀（`AC-004a`）不参与数值。
- T 编号仍只由 `keel task add` 分配。传 `T` 时报错，并指向 `keel task add`。
- 规格收口：
  - `constraints.md` 的 `id/scan-word-boundary` 改为「编号续编跑 `health-lint --next-id`」，陷阱表移到脚本注释，只留一句「手写 grep 时必须整词加数值序」，给没有插件的场景用；
  - `incremental-mode.md:5-15` 的循环删除，改为命令；
  - `bugfix/SKILL.md:51`、`design-template.md:448`、`feature-flow.md:72`、`full-mode-steps.md:5`、`inline-entry.md:18`、`external-insights.md:24`、`design-context.md:116` 都改为指向这条命令或 constraints 的那一条。

**P2-05 + P3-13 `--report drift --target <根>`**
- 常量从插件内各 skill 的 `references/realign.md` 读取，用 `**\`name.vN\`**` 形式匹配；system-design 一个文件里有两个常量。产物与常量的对照表写在脚本里，内容取自 `schema-drift.md:9-18`。
- 对每个产物，读 frontmatter 的 `spec_version`，输出四态：
  - `current`：等于常量；
  - `drift`：小于常量。按 `.vN` 的**数值**比较；
  - `legacy`：没有该字段，或前缀对不上；
  - `ahead`：大于常量，即项目产物比本机插件新（Codex R1 #9）。处置：不计入 `drift_score` 的分子分母，回扫遇到即停，提示先升级插件。排除后分母为 0（全是 `ahead`）时，该项按「没取得报告」处理：不计分、权重按比例缩放；没有任何产物时仍按现行约定返回 1.0（Codex R2 #3）。
- 00-baseline 的结构性检测照搬 schema-drift.md 的现有判据。codebase-insight 只比 `schema_version`；「代码改没改、缓存是否过期」（git diff 判据）是它自己的缓存机制，归 `retrofit/references/codebase-insight.md` §缓存机制，不进 drift 报告（我的决定）。删除 schema-drift.md 前，把该半条判据确认已在 codebase-insight.md 里，缺则移过去。
- 输出时附上各状态计数，sync 用它算 `drift_score`。
- 规格收口（判定只留在工具里）：
  - 删除 verify 的「schema 漂移」阶段、`schema-drift.md`，以及 `schema-drift-report.md` 的登记，`verify/SKILL.md:26`、`consistency.md:106-108` 同步删除；
  - `pipeline/references/realign.md` 的扫描步和「只预览差距」，改为跑这条命令；
  - 「A/B 类 skill 回扫子流程骨架」第 1–2 步，改为「从 drift 报告拿到本 skill 的差距清单」；
  - 各 skill `realign.md` 骨架里复述第 1–2 步的地方，改为链接这条命令；
  - pipeline 的一次性升级提示，直接调这条命令，不再委托 verify 子代理；
  - sync 侧一起切换：`sync/SKILL.md:104` 的「只合并已有 verify 结果」、`health-scoring.md` 的 Schema drift 行与计分条件（:24、:27、:36）改为取自 drift 报告，保留「没取得报告时该项不计分、权重按比例缩放」的语义；
  - `pipeline/references/realign.md:96` 指向被删章节的链接改指 drift 报告说明；`README.md:139` 公布的旧入口删除；
  - 收口后 grep `schema-drift` 与「schema 漂移」，只允许出现在历史文档（docs/ 下设计稿与审计记录）里。

### 段 3：提交钩子、门与文字（3.19.0）

**P-SIZE 文档登记与强制（新增）**

现状（2026-12-23 实测本机 22 个项目、636 份 devdocs 文档）：
- 每行字节数从 39 到 1776 不等，行数阈值不可靠，体积按**字节**算。
- 主文档中位 13–25 KiB；超过 32 KiB 的 69 份（其中 37 份在一个旧项目）。
- 规则散在四处：K4（96 KiB，只管 04 与 backlog，提交时拦）、`layout/size-cap`（96 KiB，全部文档，只警告）、各 skill 的行数建议（如 01「超过 300 行可拆」）、sync 归档触发器。
- 新建失控：实测出现 `design/`、`ref/`、`fcit/`、`swagger/`、`sop/` 等十余个未登记目录；`layout/unknown-path`、`layout/unregistered-split` 只警告。

设计：
- **唯一登记处**是 `skills/shared/devdocs-layout.md` 的清单表：每种文件登记路径、owner、主文件（索引）。它已是「允许存在什么」的真源，M3 不换格式（结构化归 M4）。清单解析从 health-lint 的 `load_layout` 移入 keellib（health-lint 已在 import `keellib.gates`，照此改为 import），keel 与 health-lint 共用一份解析。
- **体积只有一组常量**，在 `keellib/gates.py`：目标 `SIZE_TARGET = 32 KiB`，浮动 20% 按警告区间（用户确认）：
  - ≤ 25.6 KiB（目标 × 0.8）：不提示；
  - 25.6–38.4 KiB：K4 警告「接近上限，下次改动前按登记的形态拆分」，不拦；
  - 大于 38.4 KiB（目标 × 1.2）且本次比 HEAD 变大：K4 拦截；变小或不变一律放行，存量大文件不会被一次性拦死。
  - K4 的作用范围从「04 与 backlog」扩到全部 `docs/devdocs/**/*.md`。原 `SIZE_CAP = 96 KiB` 删除。
  - 档位按单次命中算（Codex R1 #4）：每条 K4 发现自带档位，警告区和只警告文件固定为 `warn`，超限变大为 `block`；项目用 `keel gate K4` 调档只能把 `block` 降为 `warn`，不能把 `warn` 升为拦截。现有「每门一个档位」的取档逻辑改为「取发现自带档位与项目档位中较低者」。
  - **只追加的文件**（`archive/**`、`00-feature-log.md`）在 M3 只警告不拦：它们没有登记的拆分形态，拦了没有出路；它们在 M4 随需求台账重组（需求做完即丢弃、日志结构化）。`backlog.md` 由 `render.py` 整份生成，详情外置后索引行本身仍可能超限，拆了也会被重建，所以同样只警告（Codex R1 #2）。有资源目录形态且手写的集中文件（`05-bugfix-log.md` → `bugs/BUG-<N>.md`、`05-insights.md` → `insights/INS-<N>.md`）照常拦，出路是转资源目录（我的决定）。豁免名单写在布局清单表里（新增一列「体积门」：`拦`/`只警告`），不写在代码里。
  - `layout/size-cap` 改读同一组常量，报「超过 38.4 KiB」的文件（与 K4 拦截线一致），只做体检报告。SessionStart 的 `checks/devdocs-layout` 继续统计它，提示文字里的「96 KiB」改为取常量。
- **新建受控**：新加门 K6，只看**本次新增的文件**。未登记路径在编辑后与提交时都查；分册是否进主文件索引**只在提交时查**，因为建分册天然先写分册再改索引，编辑后查会在中间态反复报（我的决定）：
  - 路径不匹配清单任何一行：拦截，出路「放到 `docs/devdocs/` 之外（如 `docs/` 下自管目录），或在插件的 devdocs-layout 登记」。
  - 新增的分册在它的主文件里找不到文件名：拦截，出路「在主文件的分册索引里加一行」。这就是「索引 + 详细」的机器保证。提交时主文件内容从 **Git index** 读（`git show :<path>`），不读工作区；主文件不在 index 里也算没进索引（Codex R1 #3）。
  - 已存在的文件不查，存量未登记目录不受影响（我的决定）。
  - K6 与 K1–K4 一样可按项目调档（`keel gate`），K5 仍不可调。
- **结构规则写一处**：devdocs-layout 新增一节「拆分形态」：主文件只留概览与分册索引，内容只在一个文件里出现；被拦时按清单里该文件的分册行或资源目录形态拆，没有登记形态的先登记。错误信息只链接这一节。
- 规格收口：`requirements/SKILL.md:88` 的「超过 300 行可拆」、`case-design.md` 拆分规则里的大小描述、devdocs-layout「三类阈值的分工」表、`realign-scope-health.md:245`、K4 的 FIX 文案，统一改为链接这一组常量与「拆分形态」节。sync 归档触发器（400/500/400/300 行 + 状态）管「哪些可归档」，不是体积，保留。
- 本插件仓自身没有 `docs/devdocs/`，K6 只在用户项目生效。

**P2-06 `--skills-dir` 规则 `skill/spec-version-sync`（blocker）**
- 工具保证的范围限定为「**产物出处的版本 = 常量**」（Codex R1 #11）。Migration Matrix 要随 bump 补一行，这仍是规格要求，工具不判。
- 对每个 `skills/*/references/**/realign.md` 中的常量 `name.vN`，扫描**产物的出处**：`skills/*/templates/**/*.md` 与 `skills/shared/scripts/keellib/*.py`。每一处 `spec_version: name.vM` 只要 M ≠ N 就报 blocker。按前缀配对，不需要人工维护对照表。
- 不扫 `references/`：那里的版本号多是 Migration Matrix 里的历史值（如 `system-design/references/realign.md:54` 的 `tasks.v2`），不是产物出处。没有对应常量的前缀（如 `workspace-topology.v2`）跳过不报（我的决定）。
- 这是新增规则，需要同改三处计数：脚本头、argparse description、health-lint-implementation.md。
- 规格收口：
  - `constraints.md` 的 `realign/bump-sync-three-places` 改为：常量与产物出处的一致性由 `skill/spec-version-sync` 检查；Migration Matrix 补行仍按本条手动做；
  - `external-insights.md:34-41` 里 `05-insights.md` 的 frontmatter 产出示例移到新模板 `skills/requirements/templates/insights-template.md`（生产方照它写，检查器也扫得到），external-insights 改为引用该模板；`:69` 的「当前 `ins.v1`」改为链接 insights/realign.md；
  - `constraints.md:329`「新增 scope 需 bump `realign.md` 的 `spec_version`」是悬空句（pipeline realign.md 没有常量，自拆仓起就是这样），删掉 bump 这半句。

**P2-12 编号检查（只警告）**
- pre-commit：编号检查放进现有的 `keel check --staged` **内部**（经垫片自动更新，存量项目不用重装 pre-commit 钩子）：
  - 加一项检查：用 `git diff --cached -U0` 取新增行，排除 `docs/` 下的文件和所有 `*.md`；
  - 命中编号正则 `(?<![\w-])(F|REQ|AC|US|UT|IT|E2E|T|BUG|ADR|INS|CON)-\d+[a-z]?(?![\w-])` 就打印文件、行和编号；
  - 只打印警告，不影响 `check --staged` 的退出码，不拦提交。
- commit-msg：`git-hook install` 增装 commit-msg 钩子，调 `keel check --msg <file>`，用同一正则扫提交信息，只警告。安装方式与 pre-commit 一样：带标记行，串接旧钩子。
- 存量项目要重跑一次 `keel git-hook install` 才有 commit-msg 钩子。SessionStart 现有的注入里加一行：已装 keel pre-commit 但没装 keel commit-msg 时，提示「运行 keel git-hook install 补装」（我的决定）。
- 正则和扫描逻辑放在 keellib，两个入口共用一份。
- shell 外壳仓的 Commit 2 带 T-XX 是规定的例外，警告文字里写明「外壳仓 Commit 2 可忽略」，不做拓扑判断。
- 规格收口：
  - 「代码、测试名、提交信息零 keel 编号」的真源放在 `shared/card-flow.md`（dev-workflow 和 bugfix 共用的单卡流程），写一次，并注明「inline 项目由提交钩子警告」；
  - `dev-workflow/SKILL.md:69,115`、`bugfix/SKILL.md:71,83,109,138`、`skeleton-examples.md:102-104`、`case-design.md:92`、`verify-report.md:134`、`test-report-template.md:108`、`sync/SKILL.md:102`、`trace-mode.md:3,9` 改为链接或删除；
  - `workspace-topology/references/protocol.md:120` 的悬空标题引用改为指向 card-flow；
  - 迁移说明（`dev-workflow/references/realign.md:70`、`verify/references/realign.md:16`）和「不新增标注」类规则（`code-self-describe/SKILL.md:60`、`standards/references/code.md:103`）保留，它们说的不是同一件事。

**P3-10 feature-flow 轻量模式改链接（纯文字）**
- `feature-flow.md` §轻量模式里复述的规则，改为逐条链接各规则的出处：编号扫描（改为 `--next-id`）、义务按档计算、追溯矩阵格式、建卡（`task-breakdown.md`）、M 标识登记。
- 保留 feature-flow 独有的 4 条：pipeline 直接追加、不委托；不改 02、03 只补最小用例；降级声明；转完整模式的停止条件。
- 与 `:64` 重复的那句合并进链接。

## 7. 验证

- 每段的 Python 改动都带单测：keel 放在 `skills/shared/scripts/tests/`，health-lint 放进 `--selftest` 的夹具，夹具要覆盖以下情况：
  - 段 1：
    - set 成环被拒并报路径；
    - `--plan` 给出闭包和拓扑序，已解开的依赖不入队；
    - 存量环被报出；
    - `groups` 排除 move 卡；同组一张已归档、一张待审时，名单与 `task diff` 都含已归档卡（同一选择函数）；
    - `superseded_by` 拦住「进行中」，其他状态不拦；
    - 生成区显示失效前缀。
  - 段 2：
    - `--next-id` 能数到只被引用的号、能数到 archive 里的号，按数值序比较（v10 > v9），并拒绝 `T`；
    - drift 报告覆盖四态，以及 design.v3 与 design.v10 两个方向的数值比较（项目 v10 对插件 v3 → `ahead`）；只有 `ahead` 产物时评分该项不计分。
  - 段 3：
    - spec-version-sync 能抓到模板与常量不一致的情况；
    - K4：25.6 KiB 以下静默、区间内警告、38.4 KiB 以上变大才拦、变小放行，范围覆盖 01/02/03 而不只 04；`archive/**`、`00-feature-log.md`、`backlog.md` 只警告；**默认配置下**断言退出码：警告区与只警告文件为 0，超限变大为拦截；`backlog.md` 用「详情全外置、索引本身超限、再加一条」场景；
    - K6：未登记的新文件被拦、已存在的未登记文件不拦、新分册未进主文件索引在提交时被拦而编辑后不报；索引三种输入：只暂存分册（工作区已补索引）被拦、两者都暂存通过、主文件不存在被拦；`keel gate` 可调档；
    - 编号检查：新版插件的会话刷新垫片后，已装的 pre-commit 无需重装即调用新检查（实测一次插件版本目录切换）；commit-msg 缺失时 SessionStart 提示补装；
    - pre-commit 和 commit-msg 只警告，不改退出码，`*.md` 与 `docs/` 下的文件不报；
    - 已有的串接钩子仍会执行。
- 每段都跑 `check-python.sh`；段 1 和段 3 改了 keel 或钩子，加跑 adapters 与 checks 测试。`health-lint --skills-dir skills` 必须 0 blocker（段 3 之后包含新规则）。
- 文字改动后，grep 被收回的配方和判据关键词，确认原复述处只剩链接或命令。
- 每段做一次 Codex 差异审查，直到 PASS；三段结束后做一次全分支审查。
- 测不到的部分：K4/K6 在真实项目里的误拦率（计划阶段对本机项目做一次只读模拟统计）、commit-msg 在各 Git 客户端下的表现、shell 布局下的警告体验。

## 8. 留给实施者

- 命令和标志的确切拼写、YAML 输出的字段名：遵循本稿的语义，在计划里定下来。
- 各节被删文字的精确范围：以本稿列出的位置为起点，grep 补全，被删的内容按「一条规则只写一处」处理。
- K4/K6 在 Post 钩子与 pre-commit 两处的接入，沿用 K1–K4 现有的接入方式。
