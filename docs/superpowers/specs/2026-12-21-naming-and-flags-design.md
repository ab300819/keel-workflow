# 三方审查第二批：档位命名统一 + 收子指令

> 状态：已实施（3.9.0） · 2026-12-21 · 来源：三方全局审查（opus / gpt-astra / gemini-neon）对齐结果第二批 · Codex 审查 r1 FAIL（4 blocker）、r2 FAIL（5 blocker）、r3 FAIL（1 blocker）后修订
> 用户原话：「skill 描述是否有模糊判断的地方……是否还在子指令，认知复杂的点？」；拍板：档位 A、flag A。

## 意图

审查认为 keel 的认知负担有两个来源：
- 同一个词在不同旋钮里含义不同。
- 用户和模型要记一批子指令 flag，而共享规格早已规定不这么做（`task/intent-normalization`、`realign/single-entry`、`realign/no-direct-user-call`）。

本批只做收口：让名字一词一义，把规格自己禁止的 flag 写法从正文里删掉。

## 目标 / 非目标 / 反目标

**目标**
- 同一个档位只有一种写法。
- 用户面不再出现动作 flag。
- 回扫入口与规则一致。
- 两处相反的定义只留一种。

**非目标**
- 不改 keel CLI 和脚本的参数，例如 `task set --skip-trace-reason`、`backlog park --note`、health-lint 的 `--since-baseline`。CLI 是工具接口，不是用户语法。
- 不改 review_profile 的枚举（fast / guarded / audit / move），它写在 `schema.py` 和台账里。
- 不全仓重命名 P0–P3。
- 第三批的内容不在本批做。

**反目标**
- 删 flag 不能让授权变成模型裁量。原来由 flag 触发的写入、外发、豁免和无人值守，改后都必须是**用户明确说了**才触发，并且原有的确认步骤原样保留。这里的授权类动作指：写代码仓内的元信息、把内容外发给外部审查方、豁免检查、无人值守、提交。skill 写自己的 devdocs 产物不属于这一类，比如 onboard 智能检测在缺少 `00-context.md` 时生成它，这一行为不变。智能检测不能选中授权类动作。依据是 `task/intent-normalization` 的「授权不可由模型自行升格」和 `task/consent-at-action`，这里只引用，⛔ 不复述。
- 每个模式的行为不变，只换触发方式，从敲 flag 改成用户原话。
- 不新增概念、字段或兼容层。

## 方案

### 1. 档位名字（用户选 A）

| 旋钮 | 现有写法 | 改后 |
|---|---|---|
| 功能模式 | feature 正文：轻量/完整/深度<br>pipeline 回报私有字段：`harness_depth: Lite\|Standard\|Deep`（`pipeline/SKILL.md:118-125`、`:143`）<br>feature 回报：`mode: lite\|full`（`feature/SKILL.md:109`） | 全部改为 **轻量 / 完整 / 深度**。pipeline 回报字段改名为 `feature_mode`。feature 回报 `mode` 取同样三个值，修掉「完整和深度都记成 full」造成的信息丢失 |
| 交互详略 `ceremony`（握手） | `fast / standard / deep`，正文里还有「快速档」「fast 时」等写法 | 改为 **少确认 / 默认 / 逐步确认**。system-design 正文已经在用这组词 |
| 审查档 `review_profile` | fast / guarded / audit / move | 不变 |

改动点：
- `constraints.md:159-160`（真源，含 fast 免确认不免交代那一条）、`:219`
- `pipeline/SKILL.md:118-125`、`:143`
- `feature/SKILL.md:24`、`:43`、`:109`
- `feature/references/full-mode-steps.md:7`（按 fast 免四次确认）
- `requirements/SKILL.md:49`、`:69`（「快速档」）
- `verify/references/case-design.md:28`

`feature/SKILL.md:43` 的「两者独立，不得互推」保留，但不再提 Lite/Standard/Deep。撞名消失后，这句仍然防的是语义上的互推，例如「深度做」不等于「多问我」。

**旧断点**：
- 现状：`ceremony` 随断点持久化，续做时原样恢复（`constraints.md:164`）。没有脚本读取这个字段，但模型会读。
- 处理：在 `task-orchestration.md` 的断点节加一行对照：`fast/standard/deep` 分别对应「少确认/默认/逐步确认」，旧 `mode: "--headless"` 对应 `unattended`。⛔ 对照只翻译值，不推断授权。
- 理由：一行固定对照比「由模型自行理解」可靠，又不需要写迁移脚本。

`constraints.md` 的 `spec_version` 从 v24 升到 v25。

### 2. P0–P3

verify 已经在 `p-severity-rubric.md:5` 和 `case-design.md:30` 写了消歧说明。唯一确实混用的是 `verify/templates/test-cases-template.md:136`、`:152`：REQ 本身没有优先级（`requirements-template.md:104-106`），「P0 REQ」实际指的是所属目标 F 的优先级。把这两处改为「P0 目标下的需求条目」。

### 3. 回扫入口

**规则如实化**：
- 现状：`realign/single-entry` 写的是「统一通过 /pipeline 入口」，但 `pipeline/references/realign.md:3` 和 feature、bugfix 的路由表（`feature/SKILL.md:22`、`bugfix/SKILL.md:22`）都允许按 F 或 BUG 定向对齐。feature 和 bugfix 本身就是编排层。
- 改为：用户发起回扫的入口是编排层，pipeline 负责整仓，feature 和 bugfix 分别按 F 和 BUG 定向。原子 skill 的回扫只接收握手 task。
- 改动点：`constraints.md:331`、`:333`

**收掉原子 skill 的直达入口**：

| 位置 | 改为 |
|---|---|
| `requirements/references/insights/realign.md:20`「或直接调用 requirements 并说明回扫洞察日志」 | 删除直达入口，只留 pipeline 握手 |
| `verify/SKILL.md:21` 阶段表里的「回扫」 | 注明只接收握手 task |
| `dev-workflow/references/realign.md:17`、`:85-87`、`:151` | 「编排层在握手 task 写『回扫开发』，可限定 T、F 或全部已完成任务」，跟回扫设计、回扫用例的写法一致 |
| `pipeline/references/realign.md:47` | 握手 task 写「回扫开发，全部已完成任务」，定向时写「回扫开发 T-XX」 |
| `feature/SKILL.md:22` | 握手 task 写「回扫开发 F-XX」 |
| `bugfix/SKILL.md:22` | 握手 task 写「回扫开发 T-XX」 |
| `verify/references/realign.md:65`、`:76` | 把「dev-workflow --realign」改为「回扫开发」 |
| `onboard/SKILL.md:31`、`onboard/references/realign.md:20` | 删掉 `/onboard --realign` |
| `retrofit/SKILL.md:23`、`:118` | 删掉 `/retrofit --realign` 和判断树里的 flag 分支 |

**弃用期（我的决定，请批注）**：
- 现状：`realign/deprecated-alias-one-version` 要求旧入口在 SKILL.md 和运行时输出都标注 deprecated，保留一个版本。onboard 和 retrofit 的 `--realign` 从来没有按这条标注过，只写了「推荐用户入口为 pipeline」。skill 也没有可靠的「运行时输出」可以挂这类提示。
- 处理：本次直接删除这两个入口，同时删掉这条规则（`constraints.md:334`）。
- 理由：这条规则现在没有任何执行载体，留着只会让每次收口都先违反它一次。
- 不这么做的后果：要先在 3.9 加 deprecated 标注，到 3.10 才能删，本批要拆成两个版本。

### 4. 用户面 flag 改为自然语言意图（用户选 A）

统一做法：
- 「运行模式」节的 flag 列改成「用户怎么说 → 进入哪个模式」，只写一两个典型说法，不写关键词表。
- 模式名保留为中文词。
- 委托方在握手 `task` 里写模式名，不再写 flag。
- 每个模式的行为和确认步骤不变。

| skill | 删掉的 flag | 改后 |
|---|---|---|
| onboard | `--read` `--update` `--realign` | 读取 / 更新。读取模式在 `00-context.md` 缺失时仍然只提示、不转更新（`onboard/SKILL.md:91`），智能检测的行为不变。`constraints.md:254-255` 的规则名不变，正文里的 flag 改为模式名 |
| agent-memory | `--update` `--restructure` `--bypass-state-check="<原因>"` | 更新 / 重组。一次性豁免改为「用户明确要求豁免，并给出 ≥10 字的原因」，后续建立 baseline 等行为不变（`agent-memory/SKILL.md:120-136`）。⛔ 模型不能自己提出豁免后当作已授权。`retrofit/SKILL.md:204` 的 `Task: /agent-memory --update` 改为握手 task 写「更新」 |
| sync | `--archive [类别] [--release v]` | 归档：用户说「归档」，可带类别和版本号。引用处统一改为「sync 归档」，涉及 `docs/architecture.md`、`skills/shared/devdocs-layout.md`、`sync/references/archive.md`、`system-design/templates/archive-rules.md`、`pipeline/references/realign-scope-health.md`、`health-lint.py:639` 的提示文字 |
| code-self-describe | `--init` `--update` `--audit` `--force-code-docs` | 初始化 / 更新 / 审计，可带路径。`--force-code-docs` 改为：`code_metadata_write_policy=explicit_opt_in` 时（shell 和 linked 都是）默认跳过，只有用户明确要求把元信息写进代码仓时才执行，执行前按代码根逐个确认（原有确认保留）。⛔ 普通「更新描述」不构成写入授权。调用方 `dev-workflow/SKILL.md`、`dev-workflow/references/task-orchestration.md`、`refactor/SKILL.md:55`、`refactor/references/devdocs-integration.md` 改为握手 task 写「更新」 |
| dev-flow | `--audit` `--explore` | 两个外审触发条件都保留：高风险 `risk_flags`，或者**用户明确要求异种外审**。⛔ 普通「审一下」不触发外审，因为外审会把 diff 发给外部审查方。探索模式由「用户说先探一下或调研」触发。删掉 Flags 节，这两条并入已有的判断表（`dev-flow/SKILL.md:67`、`:104`、`:117-118`、`:178`） |
| board | `--scope=01\|02` | 用户说「只看需求」或「只看设计」 |
| backlog | 动作列 `--park` 等 | 动作列改为中文动作名（入池 / 改摘要 / 重新激活 / 关闭 / 取代 / 列出），CLI 列不变。`health-lint.py:381` 的提示文字改为 `keel backlog park` |
| dev-workflow | `--all` `--inline`/`--ac` `--headless` `--single-commit` | 见下 |

dev-workflow 的四个 flag 分别处理：
- `--all` 改为「批量意图」，`task-orchestration.md:23`、`:37` 已经有这一说法。
- inline 入口已经是自然语言触发，删掉「显式写法」括注和 flag 名（`inline-entry.md:1`、`:9`、`:108`，`task-orchestration.md:24`、`:39`）。
- `--headless` 改为「无人值守（握手 `unattended: true`，用户明说才成立）」，授权语义沿用 `constraints.md:162-171`。涉及 `task-orchestration.md:111`、`:248`、`:275`、`:293`、`:307-321`、`:343`，以及 `realign.md:151`。断点的 `mode` 取值改为 `unattended` / `interactive`。`resume_command` 改为 `resume_hint`，内容是续做时可以直接说的一句话。同步修改 `auto-mode.md:40`、`:72` 的报告契约，以及 `task-orchestration.md:331` 的续做范围约束（只用 T 区间，不生成 M 指定符），这条约束要挂到 `resume_hint` 上。
- `--single-commit` 改为「用户要求代码和文档一次提交，仅限 inline 拓扑；shell 和 linked 提示跨仓不能合并」。同步修改 `task-orchestration.md:285` 和 `workspace-topology/references/protocol.md:118`、`:131`、`:159`、`:171`。

`constraints.md:172` 那句「本范围内的协议参数（`--review-profile` / `--no-realign` / `--force-code-docs` 等）保留」改写为：「keel CLI 和脚本的参数是工具接口，不受本条约束。」原句的问题：
- `--review-profile` 的现役写法是 CLI 的 `--profile`。
- `--no-realign` 作为用户 flag 已经没有出现处，它对应的持久决策和当场确认（`constraints.md:175-176`、`pipeline/references/realign.md:205-206`）不受影响。
- `--force-code-docs` 本次删除。

`verify/SKILL.md:17` 向用户解释 `--readiness` 的地方一并改成模式名。

README.md 和 `docs/architecture.md:360` 中的用户示例同步修改。

### 5. postcheck_pending 与追溯暂缓

- 删除 `constraints.md:537` 里的 `/postcheck_pending`。
- `dev-workflow/SKILL.md:140` 的「跳过后置测试 … 标 `postcheck_pending`」写错了动作：真实字段 `skip_trace_reason` 的含义是**暂缓后置追溯校验**，测试本身照跑，暂缓后仍须补跑（`verify/references/run-and-accept.md:11`）。改为「暂缓后置追溯校验：`--skip-trace-reason "<原因>"`（批量报告单列）」。
- `constraints.md:571` 的 `--skip-trace` 改为 `task set --skip-trace-reason`。

### 6. 不改

`requirements/references/context-mode.md:29` 的 `/retrofit --baseline-update` 是有意写的反例，已经加了 lint 豁免。

## 不在本批

- 第三批：constraints 瘦身、收尾测试与 sync 的单一负责方、due / pending_reason 没有消费方、sync 的历史节和双写、旧 skill 名残留、feature「依据不足」没有出路。
- 三方各自单独提出的约 50 条 medium / low 还没核对。

## 验证

lint 在改前已经是 0/0，它不能证明本批完成。验收以下面的残留 grep 为准，每个命中文件逐个处理。

1. 残留 grep，三条都排除「旧断点对照」那一行：第二、三条的输出应为空；第一条会命中合法的 CLI 参数（例如 `backlog park … --note`），通过标准是逐条分类后没有用户面 flag。fixtures、`docs/superpowers/`、`docs/audits/` 的历史记录，以及 `context-mode.md:29` 的反例除外。
   ```
   # 用户面 flag（含裸写）
   grep -rnE -- '--(read|update|restructure|bypass-state-check|archive|init|audit|force-code-docs|explore|scope|all|inline|ac|headless|single-commit|realign|readiness|skip-trace|park|note|reactivate|close|supersede|list)\b' skills README.md docs/architecture.md docs/workflows.md | grep -v '旧断点对照'
   # 旧断点对照那一行写在 task-orchestration.md，以「旧断点对照」开头，上面的 grep -v 已排除
   # 对上一条的命中逐条判断：keel CLI 和脚本参数（task/backlog 子命令、health-lint 参数、git 参数）保留，其余清掉
   # 档位旧写法
   grep -rnE 'harness_depth|\b(Lite|Standard|Deep)\b|mode.*\b(lite|full)\b|快速档|postcheck_pending' skills README.md docs/architecture.md docs/workflows.md | grep -v '旧断点对照'
   grep -rnE 'ceremony|交互详略' skills | grep -E '\b(fast|standard|deep)\b' | grep -v '旧断点对照'
   # 按 fast 分支但没写 ceremony 的地方：人工过一遍 grep -rn '为 fast\|fast 时' skills，区分 review_profile 和交互档
   ```
2. `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`：保持 0/0。这一步只能挡住 flag 被删后仍有 `/skill --flag` 引用的情况。
3. `bash scripts/check-python.sh`（`health-lint.py` 的提示文字有改动）、`git diff --check`。
4. 读规格检查路由，这一步不能证明运行时行为：
   - 「帮我归档一下需求」应进入 sync 归档。
   - 「只看设计」应进入 board 的 02 范围。
   - 「深度做这个功能」应选功能模式「深度」，不改交互详略。
   - shell 项目里说「更新模块描述」，code-self-describe 应跳过，不写代码仓。
   - dev-flow 里说「审一下」，并且契约里没有高风险 `risk_flags` 时，不触发外审。
5. 两份 manifest 升到 3.9.0，constraints 升到 v25。不 push。

## 留给实现者

- 每个 skill「运行模式」节的具体措辞。
