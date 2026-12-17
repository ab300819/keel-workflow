# 规格只约束流程：清理替模型推理的规则（设计稿）

> 状态：用户 2026-12-17 批准，已实施（3.3.8–3.3.12，分支 `refactor/reasoning-cleanup`，未合并）。分支 `refactor/reasoning-cleanup`（基于 main aa790a3）。

## 1. 为什么做

用户 2026-12-17 确立的原则：规格只约束流程/编排——走哪些环节、谁判档、何时停、何时问用户、确认点要带的事实与证据链、完成/对齐要可复算的证明；环节内的分析、推理、取舍（思考步骤、启发式、数字阈值、枚举映射表、数量配额、固定问题清单、写作篇幅/措辞模板、判断倾向/人设句）由模型自行裁量。**流程层不允许裁量。**

全仓只读扫描 + 逐条原文核实后，共约 85 条规则在替模型推理。其中一部分不只是"啰嗦"：它们用拍定的数字决定流程走向（升档、转路由、判 Blocker），直接删掉数字会把路由交给模型静默裁量，违反后半句原则。本稿的核心就是给这类规则一个统一处理。

## 2. 目标 / 非目标 / 反目标

- **目标**：每条规则归入一类并按该类统一处理；被门或路由消费的规则连同消费方一起改；不新增副本；按批提交，每批可单独审查与回退。
- **非目标**：
  - 并行会话 `fix/process-gates` 负责的三处：`test-cases` 交代"命中表中哪一行"、`feature` 档位判定"无依据按是"、`system-design/references/incremental-design.md` 约 :114 的接口兼容性三条。
  - `prd` / `prd-brainstorm` / `prd-parser` 的全部条目：用户已在另一会话着手去掉 prd 相关内容、整合进 requirements 并改用"用例"描述（2026-12-17），同理 `requirements` 全部条目、`pipeline` 中与 prd 衔接的路由（:112-115 字数判定与 maturity 路由）也交给该会话（用户 2026-12-17 选定）。本稿 §5 中涉及这些文件的行仅作移交清单（`[移交]`），不实施；移交清单见 `/tmp/keel-handoff/to-requirements-merge.md`。
  - 核实中顺带发现、但属于流程缺陷而非替推理的问题，只记录不改（§8）。
  - 把规格阈值做成脚本检查（例如 review_pending drain 阈值、realign 健康分）——按 ROI 判据另议。
- **反目标**：改着改着造出新概念或新确认点；为放降级的启发式新建 reference 文件；把同一条规则复述到多处"以便查阅"。

## 3. 已定的处理（用户逐项选定）

| # | 问题 | 用户选择 |
|---|---|---|
| D1 | 决定流程走向的阈值怎么处理 | **提议 + 确认**：删数字；模型给出档位/路由提议并附依据，在所属 skill **已有**的确认点由用户裁定 |
| D2 | 没人可问时（fast、无人值守、headless） | **取保守档并记理由**：走更重的那条路（如 guarded 而非 fast、需要设计而非跳过），依据写进该 skill 已有的交代位置 |
| D3 | 提交门 Blocker 留哪些 | **代码形状降级，覆盖率有报告才留门**：行数/参数/嵌套/重复/单文件 → Suggestion，须拆分或写明理由；覆盖率低于最低值只在项目产出覆盖率报告时判 Blocker，并引用报告数字；无报告时同样降为附理由的 Suggestion；安全与正确性仍为 Blocker |
| D4 | 分批方式 | **按规则类型分批**（§6） |

## 4. 规则分类与统一处理

| 类 | 判据 | 处理 |
|---|---|---|
| ROUTE | 结果决定走哪个环节、升哪一档、是否跳过某环节、是否退回 | 按 D1/D2：删数字和计数规则；信号清单如有价值留在原处作"提议参考"（只留一处）；确认文案改为"提议 + 依据" |
| CONSUMED | 被其他 skill 的门、路由或计分消费（全部是规格层消费，**无任何阈值被 keel.py / health-lint.py / hooks 读取**，已 grep 核实） | 先改消费方的语义，再改被消费的规则；同批提交 |
| METHOD | 纯环节内方法：思考步骤、提问清单与配额、映射表、篇幅、人设/判断倾向句、示例里的数字 | 默认删除；确有知识价值且本 skill 已有 reference 可放时才移入，标"参考"；不新建 reference |
| KEEP | 核实后不属于替推理，或是产物格式/工具真源 | 不动（§5 末列出） |

**共享层新增一条规则**（唯一新增文字，放 `skills/shared/constraints.md` §5，标 `[新增]`，`spec_version` v17 → v18）：

> `confirm/route-proposal` [新增]：决定流程走向的判断（升降档、转路由、跳过或退回环节）由模型提议并附依据，在所属 skill 的确认点由用户裁定；⛔ 不得用条数、行数、比例等计数规则代替判断。无确认点（`ceremony=fast`、无人值守、headless）时取更保守的一侧并按 `fast 免确认不免交代` 写明选择与依据——这类判断不属于 `confirm/headless-fail-safe` 的"必须确认项"，不因此返回 partial。

它复用已有的 `fast 免确认不免交代`（constraints:151）与 dev-tasks 的"不确定时默认 guarded"，不另造交代格式。各 skill 只写"按 `confirm/route-proposal` 提议"加本 skill 的确认点位置，不复述规则内容。

## 5. 条目清单（按批）

行号以 main aa790a3 为准，实施时重新定位。"副本"列出必须同批收掉的复述。

### 批 1：提交门这一组（D3）

| 位置 | 现状 | 处理 |
|---|---|---|
| `code-quality/SKILL.md` 核心阈值表（:33-45） | 超最大值 = Blocker；"<3 处禁止提前抽象" | 表保留为参考数值（唯一源）；谓词改为"超最大值 → Suggestion，须拆分或写明理由"；删"<3 处禁止抽象"与"待迁移"注；反馈分级表写明 Blocker 只给安全、正确性、质量地板 |
| `testing-guide/SKILL.md` 核心阈值表（:52 起） | 低于最低值 = Blocker | 改为"有覆盖率/变异报告时，低于最低值 = Blocker 并引用报告数字；无报告 → Suggestion 附理由" |
| `dev-workflow/references/verification-flow.md:280-283` | 两张上游表机械推导 Blocker | 谓词改指上游新语义，不复述数字 |
| `dev-workflow/SKILL.md:266/306`、`references/auto-mode.md:119` | 消费 Blocker | 核对措辞仍成立；无需改则不改 |
| 副本：`onboard/SKILL.md:232-237`、`dev-tasks/templates/task-template.md:110-121`、`code-quality/references/mte-examples.md:169`、`code-quality/SKILL.md:234`、`refactor/SKILL.md:126-134,301` | 复制阈值或私有 P0 映射 | onboard 与任务卡模板改为指针；refactor 的 P0/P1 映射到 code-quality 新分级（P0/P1 仍是 refactor:191 确认点的选项，保留选项本身） |
| `testing-guide/templates/mutation-testing.md:675` | 与核心表不一致的第二套刻度 | 删 |
| `testing-guide/templates/e2e-testing.md:27` | P1 ≥80% 配额 | 删配额 |
| `ui-orchestrator` / `references/ui-quality-checklist.md:61` | 交互状态缺分支直接判 Blocker | 降为 Suggestion 附理由（UI 状态缺失属正确性的那部分由 AC 覆盖） |

### 批 2：决定流程走向的规则（D1/D2 + 共享新增）

| 位置 | 现状 | 处理 |
|---|---|---|
| `shared/constraints.md` §5 | — | 新增 `confirm/route-proposal`，bump v18 |
| `shared/constraints.md:235`（`confirm/scope-inflation`） | "≥10N 即停"，随包分发会被执行 | 删数字，保留"改动面明显超出诉求时停下确认"；"本仓实证"案例移出或删 |
| `dev-tasks/SKILL.md:146-152` | ≥2 guarded 信号或 diff>150 行/>5 文件 → audit | 删组合规则数字；信号清单保留为提议参考（唯一源）；"不确定时默认 guarded"由共享规则覆盖，删本地句 |
| `dev-workflow/references/task-orchestration.md:133` | 执行期复述 ≥5 / 150 / 5 | 删数字，指向 dev-tasks |
| `refactor/SKILL.md:228-235` | 勾满 2 条即"不可测试"并转重写 | 删计数；特征清单留作参考；判"不可测试"时在既有确认点附证据 |
| `bugfix/SKILL.md:147-160` | 复杂度清单任一命中必须走 /dev-tasks | 改为提议 + 依据，沿用该处已有的二选一确认 |
| `insights/SKILL.md:387-396` | 枚举表判"是否架构变更" | 删表；:398 确认文案改为"每条 INS 的路径提议 + 依据（触及哪些接口/数据/模块）" |
| [移交] `prd/SKILL.md:84`、`requirements/SKILL.md:148`、`pipeline/SKILL.md:115` | 字数 <200 / >2000 判"想法还是文档" | 删数字，按共享规则提议；真源留 pipeline 路由处，另两处改指针（实施时确认哪处是真源） |
| [移交] `prd/SKILL.md:227` + `prd/templates/requirements-index-template.md:32` | 开放问题 ≤20% 决定 maturity，pipeline:112-113 据此路由 | 删比例；给 maturity 时附开放问题清单作依据，在现有衔接推荐处由用户裁定 |
| [移交] `prd-brainstorm/SKILL.md:125` | 6 项 rubric ≥4 项决定澄清深度 | 删阈值与 `rubric_score`；保留"最多 3 轮"停止条件；未解决项列为开放问题 |
| `system-design/references/incremental-design.md:175` | 修订清单 >10 行就拆 | 删数字；提议拆分附依据，在 :170 确认点裁定（与 fix/process-gates 改动的 :114 不重叠，实施前核对） |
| `verify/SKILL.md:213` | 按任务类型预先判定跳过实测 | 删表；用户传 `--live` 就执行，无可交互界面时报告里写明没做及理由；无浏览器 MCP 的降级保留 |
| `verify/templates/verify-report.md:35` | 超过 5 条即退回重做 | 删条数；是否建议退回由模型提议附依据 |
| `ui-orchestrator/SKILL.md:78` | 按项目性质替用户选工具 | 保留外部 skill 清单（事实）；删路由表，改为提议 + 理由，选项结果差异大时问用户 |
| `dev-tasks/SKILL.md:101`、`dev-tasks/templates/archive-rules.md:17` | 300 行 / 15 个 / 5 个触发拆分或归档 | 无工具消费（health-lint 只用 96 KiB）；删数字，改为提议；归档真源在 `sync/references/archive.md`，模板改指针 |
| `pipeline/references/realign-scope-health.md:187` | 手算加权分 <60 / <40 告警 | 删分数阈值，只报违规项；是否做成脚本另议 |

### 批 3：被消费的规则，连同消费方改写

| 位置 | 消费方 | 处理 |
|---|---|---|
| `system-design/references/incremental-design.md:136-152` 桥接决策树叶子、:117 破坏性变更配方 | `verify:177` 检查判定项是否回答 | 保留判定项表（:128-134）与"回答判定项并写进 ADR"；删叶子结论与配方 |
| `system-design/references/solid-principles-guide.md:19-25,64-71` + `design-template.md:392` | verify 消费三态结论与 DIP | 删数字阈值与"超标强制 ADR"；保留三态 + 理由；与 design-review 重复的复杂度分级表只留一处 |
| `system-design/SKILL.md:309`、`design-template.md` §5.1 与 :110、`code-quality/references/mte-rubric.md:22`、`code-quality/SKILL.md:51` | 定死四层分层 | 删 SKILL 三行；模板分层改标"示例，按项目实际"；rubric 与 code-quality 只留"依赖接口不依赖实现" |
| `adversarial-review/references/finding-verification-rubric.md:36` | P2 参与 health_score 与熔断（SKILL:329/357） | P2 改为"影响正确性或已声明需求但不阻断"，与 :107 发现门槛一致；最佳实践类归 P3 |
| `adversarial-review/SKILL.md:100` + rubric :22/:56 + `external-reviewer-integration.md:458` | 审查维度发给外部审查方（三份） | 维度只留一处（外部 brief）；删本模型的验证思考清单与强制成因分析步骤；保留门槛、判定类别、证据要求 |
| `compound/SKILL.md:151` | 盲区输出被 `verify:80/393` 与 `--check` 消费 | 保留"发现 verify 盲区就追加到 verify-blindspots.md"；删"必答四维"与固定子问题 |
| `test-cases/SKILL.md:304-306` + 三个测试模板（`e2e-test-template.md:158`、`integration-test-template.md:20`、`test-cases-template.md:60`） | :316 每条 AC ≥1 用例被验证门消费 | 删 IT/旅程数量配额；保留每条 AC ≥1 用例与"100% AC"列 |

### 批 4：纯方法、配额、人设

| 位置 | 处理 |
|---|---|
| 人设与判断倾向句：`dev-workflow:44`、`verify:13`、`test-cases:13`、`dev-tasks:15`、`codebase-insight:16`、`system-design:22`、`adversarial-review:35` | 删；其中的职责边界半句（"不加推荐""存疑标待复判""你是协调者不是审查者""回避技术实现"）保留为一行边界 |
| [移交] `prd-brainstorm/SKILL.md:305` 必走 5W1H→角色→旅程→MoSCoW、每阶段至少问 1 次 | SKILL 只留产出目标与最终确认；方法移入已有 `references/brainstorm-techniques.md` |
| [移交] `prd-brainstorm/references/brainstorm-techniques.md:329-332` MoSCoW 配额与用户占比 | 删数字 |
| [移交] `prd/SKILL.md:214` 固定四问、`requirements/SKILL.md:198` 固定 3 题 | 保留"做假设挑战并记录结论 + 证据"；删固定题 |
| [移交] `requirements/SKILL.md:159` UI 类 US 自动补状态 AC | 删"自动补"；需要时由模型判断并在写入前确认里列出 |
| [移交] `requirements/SKILL.md:261` + rubric:32 每个 US 2-3 条 AC | 删；保留正常/异常路径覆盖 |
| "首批作质量锚点"自检（`dev-tasks:83`、`test-cases:143`、`verify:375` 及其余非 requirements/prd 副本） | 全部删；requirements 与 prd-brainstorm 中的同类句移交 |
| `bugfix/SKILL.md:106,165-170,466` 调试方法、搜索策略 | 删方法；保留根因证明门与 2 轮停止确认 |
| `system-design/SKILL.md:223-243` 设计前必问 4 项 | 删，"何时需要你拍板"（:125）为唯一真源 |
| `system-design/references/design-review.md:24` 提问配额 | 删配额，保留结论表 |
| `verify/SKILL.md:335-341,362` + 模板 :237-245 三个反思问题 | 删 |
| `refactor/SKILL.md:126` 私有优先级阈值、每函数 ≤50 行 | 并入批 1 的 refactor 处理；完成证明保留"测试通过 + 覆盖不降" |
| [移交] `prd-parser/SKILL.md:159-165,314` 每块 30-300 行 | 删；逐块确认（:327）保留 |
| `dev-tasks/SKILL.md:67` ⛔ 同文件不切多卡等 | 去 ⛔，与 :56"粒度自定 + 交代依据"一致，必要时删 |
| `commit-convention/SKILL.md:52` 思考三步；`code-quality/SKILL.md:58` 名长实证数字；`naming-examples.md:22`；`testing-guide/SKILL.md:269` 命名模板 | 删思考步骤与数字；命名模板降为示例 |
| `agent-memory/templates/best-practices.md:69,115`、`devdocs-state-template.md:17` 篇幅/条数 | 删（`:15` 10/40 KiB 是 health-lint 真源，保留；60 行上限已于 2026-08 裁定保留，只收回副本） |
| `system-design/templates/design-template.md:21` 摘要最多 8 行；`log-design-guide.md:55,61`；`code-quality/references/refactor-signals.md:25,46` | 删行数；映射表与流程步骤降为参考或删 |
| `shared/constraints.md:225` 写作自检、`:391` scope review lens 三问 | 改为维护者指引或删；确认不会在执行期被当成必走步骤 |
| `bugfix/SKILL.md:165`（清单 #12） | 删，低优 |

### KEEP（核实后不改）

`adversarial-review/references/breaker-retro.md`（无比例阈值，已基于 round_history）；`system-design/references/design-input-guide.md`（列的是待决点）；`testing-guide:68`（指导型 skill 本身）；`test-cases:178` 合并单文件阈值（产物布局，低优）；`agent-memory/templates/devdocs-state-template.md:15`（health-lint 真源）；`task-orchestration.md:130` drain 阈值（流程停点，工具化另议）；`commit-convention:48` 50 字符；`feature-log-template.md:16` 示例数字；`code-self-describe/templates/header-comment-examples.md:5`（待确认是否为 `--update` 识别的产物格式，若是则 keep）。

## 6. 分批与提交

| 批 | 内容 | 依赖 |
|---|---|---|
| 1 | 提交门这一组 | 无 |
| 2 | 共享规则 + 决定流程走向的规则 | 共享规则先于各 skill 指针 |
| 3 | 被消费的规则与消费方 | 批 2 的共享规则 |
| 4 | 方法、配额、人设 | 无 |

- 开始前 rebase 到最新 main（等 `fix/process-gates` 落地 3.3.7）；每批一个提交，`version` 按当时最新值 +0.0.1，同步 `.claude-plugin/plugin.json` 与根 `plugin.json`。
- 不 push，不合并到 main。

## 7. 防副本与验证

- **防副本**：每条改动前先 grep 关键词与数字，列出全部复述；先把副本独有信息并入真源，再删副本，最后改真源。渲染进用户项目的模板改为指针或删数字，不保留"摘录自本表，变更需同步"的镜像。
- **每批验证**：`git diff --check`；grep 被删数字（如 `150 行`、`≥ *2 个`、`20%`、`200 字`、`2000`）确认无残留；改动处的所有消费方逐个核对语义仍闭合（门、路由、确认点的选项）；SKILL.md ≤ 500 行；本次不改 `*.py` 与 hooks，若意外涉及则跑 `scripts/check-python.sh` 与两个 hook 测试。
- **行为检查**：批 1、批 2 各挑一个代表任务按新规格走读：一张有 3 个 guarded 信号的任务卡（应提议 audit 或 guarded 并附依据，fast 档下取保守档并交代）；一次函数 60 行但有测试的提交（应 Suggestion 不阻断）。格式检查不能证明行为有效，未实测部分在交付时写明。
- **独立审查**：批 2 共享规则与整体 diff 交 `/adversarial-review` 或 `codex exec`，审规则与协议是否闭合；交审时逐字引用用户原话（§1）。

## 8. 记录但不在本次范围

- `bugfix` 对"原因不明"有两套相反路由（:56/:452 必须走 dev-tasks vs :72/:103 走诊断门不必升级）——流程缺陷，建议转 `fix/process-gates`。批 2 改 :147-160 时只删计数，不解决这对矛盾。
- `ui-orchestrator` 声明了 AskUserQuestion 但正文从不使用。
- review_pending drain 阈值、realign 健康分是否做成 keel 工具检查。

## 9. 留给实施者

- 每条的具体措辞；降级内容是删还是移入已有 reference，按 §4 METHOD 判据决定并在提交说明里交代。
- 行号漂移后的重新定位；若原文与本稿描述不符，以原文为准并在实施记录里写明。

## 10. 审查后补定

- **D5 review_profile 的保守档（用户选定）**：无确认点时，模型认为可能命中 audit 信号但没有把握 → 取 audit 并记理由；完全没有 audit 迹象才停在 guarded（取代 dev-tasks 现有"不确定时默认 guarded"）。执行期复核（task-orchestration:133）同理，只升不降。行为检查的代表任务据此预期：有 guarded 信号、疑似 audit 信号的卡在 fast/无人值守下应得 audit 并有交代。

以下两条为设计者裁定，待用户审阅：

- **D1 的"已有确认点"包括最终确认摘要**：dev-tasks 快速档（:56）已规定 `review_profile` 初值由 agent 自定、在最终确认摘要逐项交代，用户在该次确认里可改——这就是 D1 的确认点，不逐项另问，不新增确认点。标准模式沿用其逐步确认。
- **各 skill 的 `spec_version` 只在必要时升**：按 `realign/bump-required-structure`，只有删掉的规则是模板必填结构或被该 skill 的 realign 当作硬校验时才 bump 并补 Migration Matrix；删引导文字、配额说明、阈值数字属 `realign/no-bump-copyedit`。实施每批前 grep 对应 `references/realign.md` 判定，结论写进提交说明。
