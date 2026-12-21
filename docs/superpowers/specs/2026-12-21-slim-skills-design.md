# skill 精简（二期剩余 + §8.7 术语未达项）设计稿

> 状态：已实施（分支 `refactor/slim-skills`，未合并）。基线 main `ada4615`（3.7.1），分支 `refactor/slim-skills`。
> 来源：用户原话「精简 skill」；角色收拢会话两份交接（二期剩余项、附录 B.5 §8.7 未达项）；本会话候选清单 v2 及复核结果。

## 1. 目的与边界

**为什么做**：每次委托都要重读 `skills/shared/constraints.md`（65.5 KB），这是 token 的大头；另外还有几个辅助 skill 不承载规则，只是转一道手或重复别处已有的内容，以及几处概念先用后定义、同一规则写在两处的问题。

**目标**：

- 减少每次运行要读的文字。
- 减少 skill 数量：27 个减到 21 个。
- 一条规则只写一处，概念先定义再使用。

**非目标**：

- 不新增能力，不改流程门、完成门和 keel 工具的行为（例外见 §3 的六项决定）。
- 不改 `docs/devdocs/` 下的产物路径、文件名和编号前缀（`05-insights.md`、`INS-`、`patterns/`、`docs/codebase-insight.md` 全部保持不变），用户项目里已有的文件不受影响。

**反目标**（技术上做完了，但出现下列情况就算失败）：

- 删掉的文字是某个门、路由、工具或其他 skill 链接的消费方，删完它们读不到。
- 合并后用户原来说的话（比如「吸收这篇文章的建议」「沉淀一下经验」）触发不到任何 skill。
- rule_id 或锚点失效，health-lint 报出新的死链。

**约束**：

- 遵守 AGENTS.md：外科式修改；一条规则只写一处，先收回真源再删副本；删除或改名 skill 时，manifest、跨 skill 链接、README、docs/architecture.md、docs/workflows.md 一起改。
- ⛔ 不升 plugin.json 版本，由协调会话统一升。不 push，不合并。
- constraints.md 内容有变时，按它开头的准入规则升 `spec_version`（v23 → v24，属于共享层版本，不是插件版本）。

## 2. 范围（用户已勾选 S1～S11）

### S1 §8.7 文档组织四项（不改行为）

| 项 | 现状（ada4615） | 做法 |
|---|---|---|
| 1 | `verify/SKILL.md:17`「旧参数名仅作同义词」，没说旧写法还认不认 | 改成一句明确的话：`--readiness` 等旧参数和自然语言一样只作为选阶段的同义词；不解析 flag，也没有必传参数 |
| 2–3 | `system-design:12`、`pipeline` 场景表、`verify` 阶段表、`bugfix` 开头都是先用 01～05 编号后解释；05 有四类文件（`05-test-report`、`05-bugfix-log`、`05-insights`、`05-refactor-*`，见 devdocs-layout.md:41–44），光看数字分不清 | 编号含义的真源定为 `skills/shared/devdocs-layout.md` 的文件表。各入口第一次用到编号时写全称或链到该表；提到 05 时一律写全文件名 |
| 5 | 深度档「强制独立审查」在 `pipeline/SKILL.md:100` 和 `feature/references/full-mode-steps.md:28` 各定义一次；feature 深度档还会另调一次 verify 文档对齐，经 pipeline 跑时与 pipeline 的后置 verify 重复 | 真源定在 feature（深度档由它定义）。pipeline:100 只留链接。去重信号沿用现有机制，不加新字段（**我的判断**）：pipeline 委托 feature 时按 constraints `#最小握手协议` 的「把阶段写进 task」约定，在握手 `task` 里写明「文档对齐由 pipeline 后置 verify 完成」。feature 看到这句就不另调；没有这句（包括直接调用）时照旧调。这一项会减少一次重复委托，结果不变 |
| 9 | `feature/SKILL.md:32` 用了 F/REQ/AC，到 :77 才解释 | 首次出现时链到 requirements 的定义（`requirements/SKILL.md` 中目标、条目、标准的释义处） |

### S2 constraints.md 瘦身

逐节查过 rule_id 和锚点的消费方（grep 范围：`skills/`、`adapters/`、`docs/architecture.md`、`README.md`、health-lint）。规则：**有消费方的条目留在原地、文字压短；没有消费方、只是解释原因或讲历史的，移到 `docs/architecture.md` 新增的「共享约束设计依据」一节**，原处不留副本。

| 位置 | 消费方 | 处理 |
|---|---|---|
| 文件头 `spec_version_notes` 版本历史 | 无 | 只留当前版本一行，历史移走 |
| §4 FUTURE 标注规范（7 个 rule_id） | rule_id 无消费方；`FUTURE` 一词在 skill 里还有 4 处使用 | 保留三态定义，各压成一行；移走说明性段落 |
| §9 分层记忆 | `state/line-length-cap`、`state/total-size-cap`、`design/adr-only-revision` 被 health-lint 和多份 reference 引用；锚点被链 2 次 | 保留这 3 条和节标题（锚点不变），其余 4 条 `layered-memory/*` 移走 |
| §11 作用域匹配 | 10 个 rule_id 都没有消费方；它自称「原则声明 + 人工 review lens，不建检测器」 | 整节移走，原处不留 |
| 差异点与跳过项（:553 起） | 本节的 `diff/numbering-scope`、`diff/readonly-generated-output`、`skip/*` 都没有引用方（`id/scan-word-boundary` 是 :528 的独立小节，只在本节引用块里被提到，不动） | 整节移走；`diff/readonly-generated-output` 的内容与 S8 一起改写，`onboard` 那半句如果仍然有用，并入 `readonly/onboard-update-mode` |
| 各节里「为什么」「实测」类引用块（共 27 行） | 逐条核对；不带 rule_id 的解释性文字没有机器消费方 | 移走；引用块里如果含规则（⛔、必须），先改写进正文再删引用块 |

**判据补充（我的判断）**：constraints 里有一类规则的主语是「写规格、设计门的人」，不是运行中的 agent，例如 §4 的 `future/*`、§9 的 `layered-memory/*`、§11 的 `scope/*`。这类规则连同 rule_id 原样移到 architecture.md，规则和编号都继续存在，只是不再随每次委托加载。主语是运行中 agent 的规则一律留下，哪怕目前没有引用。这与交接里「非运行时规则移到 docs/architecture.md」一致。反目标里的「rule_id 失效」指的是引用它的链接或工具找不到它；移走前已确认这些编号没有引用方。

实测前估计能省 8～12 KB，以实施后的字节数为准。`并行工作区`、`review_profile`、`keel 工具`等节是现役协议，不动。

### S3 删 git-safety

它要求用 `git mv`/`git rm`，理由是「否则丢历史」。这个理由不成立：git 按内容相似度识别改名，`mv` 之后再 `git add` 和直接 `git mv` 得到的历史一样。删掉整个目录，并改消费方：`dev-flow`、`dev-workflow`、`bugfix`、`retrofit`、`code-self-describe` 的协作表或正文引用，以及 README。被引用处如果确实需要提醒「删除受控文件要记得暂存」，在当地写半句，不另立规则。

### S4 commit-convention 收进 constraints

在 constraints 新增一条 `commit/style`（两三行）：沿用 `git log` 已有风格；没有既定风格时用 Conventional Commits；正文写为什么改。删掉 skill 目录，消费方 `dev-flow`、`dev-workflow`（含 `references/execution-flow.md`，如果还在）、`bugfix`、`workspace-topology/references/protocol.md`、README 都改链到这条。

### S5 删 ui-orchestrator

它只是把 UI 任务转给外部 skill，里面没有约束；客户端会按外部 skill 的 description 自己选。消费方改法：

- `shared/card-flow.md:5`、`dev-flow`、`refactor`（SKILL.md 和两份 reference）、`system-design`（SKILL.md、`design-input-guide.md`）、`insights`（随 S6 迁移）：「按 ui-orchestrator」改为「按 [UI 质量检查清单](../../../skills/dev-workflow/references/ui-quality-checklist.md)」，需要视觉设计的地方写「用可用的 UI 设计类 skill」。
- `system-design/templates/task-template.md`：这是渲染进用户项目的模板，链接在用户项目里解析不到，改为纯文字「UI 质量检查清单（keel dev-workflow）」。
- system-design 的 description「视觉设计用 ui-orchestrator」改为「视觉设计不在此」。

### S6 insights 并入 requirements

- `insights/SKILL.md` 的流程移到 `requirements/references/external-insights.md`；`insights/references/*` 一起移到 `requirements/references/insights/`。移动时删掉与 feature 重复的「架构变更判定表」，改为链接 feature。
- requirements 的选阶段表新增一行「吸收外部资料」；description 改为也覆盖外部参考、调研和评审发现。
- **写 02 的动作交出去**：insights 原来直接往 02 写决策类洞察（ADR，`insights/SKILL.md:272`）。requirements 属于 BA 角色，按角色表只写 01，所以决策类洞察改为交 system-design（设计）落 ADR；经验类洞察交给 sync（见 S7）。需求类洞察照旧写 01。分流时的用户确认点不变。
- 产物归属：`devdocs-layout.md` 里 `05-insights.md`、`insights/INS-<N>.md`、`insights/index.md` 的生产方改为 requirements；constraints 里编号消费方名单中的 `insights` 改为 requirements。
- 其他消费方：pipeline 的 insights 场景（链路改为 requirements（吸收外部资料）→ 按架构影响衔接，场景名 `insights` 保留，以免改 entry 枚举）、pipeline 现场检查表、backlog、bugfix、sync、verify 的 p-severity-rubric、verify-report 模板、schema-drift、agent-memory 模板、README、docs/architecture.md。

### S7 compound 并入 sync

- `compound/SKILL.md` 的流程移到 `sync/references/compound.md`，模板移到 `sync/templates/`。sync 的选阶段表新增「沉淀经验」，description 补上「提取可复用经验和模式」。
- `patterns/<slug>.md` 的生产方改为 sync（devdocs-layout.md 和 health-lint 夹具第 813 行）。
- pipeline close 链路由「sync（追溯与审计）→ compound → onboard」改为「sync（追溯与审计、沉淀经验）→ onboard」。
- 其他消费方：dev-workflow（SKILL.md、task-orchestration.md、executor-mode.md）、adversarial-review、insights（随 S6 迁移）、README、docs/workflows.md。

### S8 codebase-insight 并入 retrofit

- 流程移到 `retrofit/references/codebase-insight.md`。retrofit 的选阶段表新增「只读盘点代码」，description 补上「只读分析代码库，生成盘点报告」。产物仍是 `docs/codebase-insight.md`。
- constraints 的 `readonly/codebase-insight` 和 `diff/readonly-generated-output` 两条：主语改为「retrofit 的只读盘点阶段」（后一条随 S2 移走时同步处理）。
- onboard 和 system-design 原来「调 codebase-insight」的地方改为「调 retrofit（只读盘点）」；requirements 的 context-mode、refactor 的 rewrite-flow、workspace-topology 两份 reference、pipeline 的 realign、verify 的 schema-drift 一并改。health-lint 第 434 行的注释提到的是产物路径，不用改。

### S9 语言段、摘要信封、孤立文件

- 14 个 SKILL.md 的「## 语言 / Language」段（`testing-guide` 的「### 语言最佳实践」不是语言规则，不动），改为开头说明里的一句话「接受中英文提问，中文回复」（和 feature、bugfix 已有的写法一致）。不删这句话：这些 skill 会分发到别的项目，那里的 AGENTS.md 不一定要求中文。
- 9 个 SKILL.md 里完整复制的 yaml-summary-v1 信封示例，改为链到 constraints §2，只留本 skill 的 `summary.details` 私有字段。先逐个核对私有字段有没有被 pipeline 读取（pipeline 只展示「待确认事项」），有就保留。
- 删 `skills/dev-workflow/CLAUDE.md`：先 grep 确认没有引用。

### S10 refactor 的 80% 去重

`refactor/SKILL.md` 里 12 处覆盖率 80% 改为引用 testing-guide 的阈值真源；testing-guide 里「待清镜像」的登记一起删掉。

### S11 Skill 协作表收窄

各 SKILL.md 末尾的「Skill 协作」表只留真正会发生调用或交接的行（委托、交回、前置产物），删掉「互补」「可参考」类的介绍行。如果某一行承载的信息正文里没有，先移进正文再删。

## 3. 用户已定的六项决定

| # | 决定 | 落点 |
|---|---|---|
| ① | 基线项目 = 有 `00-baseline.md` 且没有 `01-requirements.md`。缺 01 但有 02 也算 | 真源写在 `devdocs-layout.md`（文件表旁），feature:31 和 bugfix:69 改为链接；bugfix 删掉「同时无 01～04」 |
| ② | P0/P1/P2 补逐档定义，各一行 | 用例优先级写进 `verify/references/case-design.md`，缺陷严重程度写进 `bugfix/SKILL.md:148`；「P0 必须全部覆盖」不变；p-severity-rubric 的消歧说明保留 |
| ③ | `harness_depth` 只给 feature 用，bugfix 只交「简单 / 复杂」 | `pipeline/SKILL.md:143` 删掉 bugfix，bugfix 的摘要字段写复杂度 |
| ④ | requirements 摘要里的 `mode: context` 保留 | 不改 |
| ⑤ | adversarial-review 的审查发现编号改为 `AR-001`，`health_score` 改为 `issue_score` | adversarial-review 的 SKILL.md、`references/`（external-reviewer-integration、cross-validation 等）、`templates/review-report.md`。`review-output.schema.json` 里既没有这两个名字，也没有引用它们的自测，所以不用改。sync 的 `health_score` 是另一个概念，不改。已有的旧报告不迁移 |
| ⑥ | 只去掉 adversarial-review 的 `--plan`、`--code`、`--content`，按文件路径自动判断审查类型 | 改 adversarial-review 的入口语法和「参数覆盖」一节。实际只有两条通道，截断判据各不相同（SKILL.md:124、156），所以判断规则是（**我的判断**）：审查对象全是文档类（`.md`、`.txt`、对话里的方案）时走文本通道，判截断看尾标记；含任何代码文件，或者默认审工作区 diff 时，走结构化 JSON 通道，判截断看缺不缺 `verdict`。混合传入时走结构化通道，因为它的截断判据覆盖全部输出。原来 `--plan` 和 `--content` 本来就走同一条文本通道，只是 brief 的措辞不同：用户原话点名「方案」就用方案措辞，否则用通用文档措辞 |

## 4. 做法比较（已选定）

| 做法 | 内容 | 取舍 |
|---|---|---|
| A 一次设计、分批提交（**选定**） | 一份设计稿，按 S 编号分提交，每个提交单独过检查 | 出问题可以按提交回退；审阅时能按项对照 |
| B 每项单独出设计稿 | 11 份设计稿 | 多数是删重复和收副本，不值得分开写稿 |
| C 一个大提交 | 一次改完 | 无法定位是哪一项破坏了消费方 |

## 5. 实施顺序与验证

**顺序**：先做不跨 skill 的（S9、S10、S1、⑤、⑥），再做删除和合并（S3、S4、S5、S6、S7、S8），然后 S2（S4、S8 都会碰 constraints），最后 S11（skill 都删完后再收窄协作表，避免返工）。

**每个提交都要过**：

- `python3 -B skills/pipeline/scripts/health-lint.py --skills-dir skills`：blocker 为 0，warning 不多于基线（1 条 fixture）。
- `git diff --check`。
- 删除或合并 skill 的提交，额外 grep 旧 skill 的**调用形式**，结果为 0：`/<名>`、`../<名>/`、`skills/<名>`，以及协作表和描述里以 skill 身份出现的裸名。下面这些是保留的产物名或场景名，按设计保留，不算残留：`05-insights.md`、`insights/INS-<N>.md`、`insights/index.md`、`INS-` 前缀、pipeline 场景名 `insights`、`docs/codebase-insight.md`、`patterns/`，以及 health-lint.py:434、:593 的路径文字。`docs/superpowers/` 下的历史设计稿和 `spec/` 也不在检查范围内。

**全部完成后**：

- `bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh`、各 `adapters/<client>/test.*`。
- 改了 `*.py`（health-lint 夹具）时跑 `bash scripts/check-python.sh`。
- 记录 constraints.md 和各 SKILL.md 改动前后的字节数，可以复算。

**验证不了的部分**：合并后自然语言能否触发 requirements、sync、retrofit 的新阶段，只能靠 description 和选阶段表的文字推断，没在真实会话里跑过。

## 6. 留给实施者自己决定的

- 每段文字移到 architecture.md 时怎么分小节。
- 协作表里「互补」行和「交接」行的具体划分（按「会不会真的调用」判断）。
- 各 reference 的文件名，只要和 §2 写的位置对得上。
