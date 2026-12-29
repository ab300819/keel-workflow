---
title: 共享约束 SSOT
status: 协议层 SSOT —— 跨 skill 共性规则
scope: 跨 skill 协议层共性
related:
  - skills/workspace-topology/（工作区拓扑：入口、协议正文、迁移手册）
generated_at: 2026-05-18
spec_version: shared-constraints.v37
spec_version_notes: |
  v37 = M6：点名做卡只提醒一次；放行后由 keel 提交文档；重构接进主流程；升级提示不再落静默标记，健康评分删除
  v36 = M5：委托与外审不点名工具；阶段判断交给 `keel next`；派活 brief 写明卡号、执行者身份和 dev-workflow
  v35 = M4：台账改为 JSON 记录并由工具独占写入，编号由工具分配；需求随分支走，新增 K7、K8；归档、合入点登记、编号扫描和旧格式读取删除，旧项目走 `keel migrate`
  v34 = M3 段 3：K4 扩到全部 devdocs 文档并分警告/拦截档，新增 K6 与编号提醒钩子；零 keel 编号收回 card-flow；spec-version-sync 接管版本一致性
  v33 = M3 段 2：spec_version 漂移判定收回 `health-lint --report drift`，verify 不再有该阶段
  v32 = M3 段 1：依赖排序、查环、审查组齐备交给 `task list --plan|--cycles` 与 `task groups`；任务字段新增 `superseded_by`；批量检查点只存台账里没有的字段
  v31 = skill 合并段 4：删去两类内容标记与对应的三态说明；完成门只保留检查与要求
  v30 = skill 合并段 2：按功能定向对齐的入口改为 pipeline 功能流程
  v29 = skill 合并段 1：移除旧上下文产物及其专属检查；三层分离的症状规则改指 K3 / K4
  v28 = M1 修冲突：`design/adr-only-revision` 如实标为人工审查；完成门测试文件路径规则改为指向 donegate.py
  v27 = 三方审查 3b：健康回扫不再落报告文件，删报告载体例外
  v26 = 三方审查 3a：修规则矛盾（组审查触发收回 verification-flow、收尾由 dev-workflow 独占、inspect 无声明写入登记为只读例外、due/pending_reason 改可空等）
  v25 = 档位一词一义（ceremony 取 少确认/默认/逐步确认）；用户面去 flag；回扫入口如实写为编排层；删两处相反定义的后置待检标签
  v24 = 精简：commit/style 收进共享层；设计依据与维护者规则移到 docs/architecture.md
---

# 共享约束 SSOT

**新增规则准入**：以下三条**全部满足**才能进本文：

1. **真跨 skill** —— 至少 2 个消费方，且它们的实现必须一致（只有 1 个消费方 = 该 skill 的私有规则）
2. **不属于任何单一 skill** —— 归得进某个 skill 的按 `doc/private-rule-boundary` 退回该 skill；来自单个项目的按 `doc/project-rule-boundary` 退回项目侧
3. **bump `spec_version`** —— 本文是协议层，新增即协议变更

⛔ **不得因为「不知道该放哪」而放进本文。** 那是协议层膨胀的唯一真实成因——它让本文从「消除重复」变成「制造依赖」。

- `doc/reference-over-copy`：已有详细 spec 优先保留在原位置，本文只声明协议层共性与指针。
- `doc/private-rule-boundary`：skill 私有规则不得提升到共享层；例如 verify 的 P 级评分仍归各自 skill 或 references 文件维护。
- `doc/project-rule-boundary`：**项目实战发现不得提拔为 skill 级默认强制约束**。单项目的语言 / 框架 / 业务域细节（类名、字段名、分层契约、设计稿锚点、该项目的 commit 与编号）一律留在项目侧 `docs/devdocs/patterns/verify-blindspots.md` 等插件位，由消费方 skill 自动加载。判据：**规则的适用域必须 ≥ 它的强制域**——一个只在某语言/某业务成立的规则挂上 ⛔ 全局强制，会让所有不适用的项目误阻断，或迫使 agent 学会无视 ⛔ 标记（后者腐蚀全体系阻断标记的可信度）。skill 侧只保留语言与领域中立的判定 + 一句"插件位会被加载"。与 `doc/private-rule-boundary` 同向：前者管 skill→shared，本条管 project→skill。

## 1. 门控标记 SSOT

### 标准标记

| rule_id | 标记 | 标准语义 | 典型触发条件 | 恢复方式要求 |
|---|---|---|---|---|
| `gate/marker-set` | `⛔ 禁止继续` / `⚠️ 必须确认` / `ℹ️ 建议` | 共享层只承认这三类门控标记 | 所有 keel 流程 skill 的阶段边界、确认点、建议项 | 不得扩展新标记，除非另开 spec bump |
| `gate/blocker-semantics` | `⛔ 禁止继续` | 硬阻塞；必须解除后才能继续 | 阶段边界、P1 阻塞、安全不变式、测试未通过不得提交等 | 必须写明可执行恢复方式 |
| `gate/confirm-semantics` | `⚠️ 必须确认` | 继续前需要用户确认或选择 | Inversion 问询、方案确认、不可自动判断的归类/迁移 | 必须写明等待用户确认的内容 |
| `gate/advice-semantics` | `ℹ️ 建议` | 推荐但可跳过，不阻塞当前流程 | P2/P3 建议、可选验证、后续优化 | 可给出恢复/后续动作，但不强制 |

### 硬规则

- `gate/two-senses`：`⛔` 有**两种合法语义**：
  - **门控**：`⛔ 禁止继续：<阻塞事实>` —— 流程在此停下，存在一个待解除的阻塞态，**必须附 recovery**
  - **禁令**：`⛔ <不得 / 禁止 / 严禁做某事>` —— 没有阻塞态，正确做法就是不做它，**不需要 recovery**（无从「恢复」）
  - ⛔ 不得因为一条 `⛔` 不是门控形式就判它不合规；也不得把禁令改写成门控来「补 recovery」——那会造出一个不存在的阻塞态。
- `gate/recovery-required`：每个**门控**（`⛔ 禁止继续`）必须附带 recovery；缺 recovery 的门控视为不合格。禁令不受此条约束。
- `gate/confirm-recovery-required`：每个 `⚠️ 必须确认` 必须说明用户需要确认什么，以及确认后的合法路径。
- `gate/advice-non-blocking`：`ℹ️ 建议` 不得写成阻塞条件；如必须阻塞，应升级为 `⛔` 或 `⚠️`。
- `gate/no-private-severity`：共享层不定义 P1/P2/P3、health score 等私有严重度；这些只可作为触发条件上下文，不可替代三类门控。
- `gate/difference-label`：若某 skill 对同一标记有更窄语义，引用本文时必须在本地标注“差异点”，不得悄悄覆盖共享定义。
- `gate/marker-scope`：三类标记只用于 skill 规格与门控输出，且标记后必须跟文字标签（`禁止继续` / `必须确认` / `建议`）。给用户的答复、进度汇报与项目文档正文不用装饰性 emoji 表达强调或状态；代码注释不用 emoji。项目用户明确要求不用 emoji 时，门控输出只写文字标签。

### 推荐写法

```markdown
⛔ 禁止继续：<阻塞事实>
恢复方式：<解除阻塞的具体动作；包含命令、文件、确认人或下一 skill>
```

```markdown
⚠️ 必须确认：<需要用户决定的问题>
恢复方式：用户选择 <A/B/C> 后，继续执行对应分支；无确认时保持只读/不修改。
```

```markdown
ℹ️ 建议：<可选优化或后续动作>
后续：<可选，不影响当前流程完成>
```

## 2. yaml-summary-v1 envelope SSOT

### envelope 字段

所有 keel 流程 skill 作为子 Agent 运行时，返回统一信封格式：

```yaml
skill: <skill-name>
status: success | failed | interrupted | partial
summary:
  headline: "一句话总结"
  details: {}
blockers: []
output_files: []
new_ids: {}
next_recommended:
  skill: <next-skill>
  args: ""
```

| rule_id | 字段 | 定义 |
|---|---|---|
| `yaml-summary/skill-name` | `skill` | 返回当前 skill 的 `name`，例如 `requirements`。 |
| `yaml-summary/status-enum` | `status` | 完整值域固定为 `success` / `failed` / `interrupted` / `partial`。 |
| `yaml-summary/headline` | `summary.headline` | 一句话总结本次子 Agent 结果。 |
| `yaml-summary/private-details` | `summary.details` | skill 私有字段唯一承载位置。 |
| `yaml-summary/blockers` | `blockers` | 通用阻塞项列表；阻塞项应能映射到 `⛔` 或 `⚠️`。 |
| `yaml-summary/output-files` | `output_files` | 本次产出或修改的文件；只读模式下可为空。 |
| `yaml-summary/new-ids` | `new_ids` | 本次生成的编号；键名按产物类型命名。 |
| `yaml-summary/next-recommended` | `next_recommended` | 可选下一步 skill 与参数，不等同于自动执行授权。 |

### 保留字段边界

- `yaml-summary/reserved-fields`：`status`、`blockers`、`output_files`、`new_ids`、`next_recommended` 是保留字段，含义不得被 skill 私有化。
- `yaml-summary/details-only-private`：skill 私有统计、模式、评分、扫描范围、差距数量必须放入 `summary.details`。
- `yaml-summary/no-status-extension`：不得新增 `skipped`、`warning`、`noop` 等 status；需要表达时放入 `summary.details`。
- `yaml-summary/status-success`：`success` 表示请求范围内闭环完成，且没有未解决 `⛔`。
- `yaml-summary/status-failed`：`failed` 表示无法完成请求范围，且存在错误或硬阻塞。
- `yaml-summary/status-interrupted`：`interrupted` 表示流程被用户或环境中断，未到达可判定完成态。
- `yaml-summary/status-partial`：`partial` 表示完成了可执行部分，但仍有明确未完成范围、需确认项或环境限制。

## 3. 委托规则

### 角色与验收

`task/roles`：判档见 [`task/intent-normalization`](#最小握手协议)。

| 角色 | 流程 skill | 产出 | 谁验收（生产方不自证） | 必须问用户的点 |
| --- | --- | --- | --- | --- |
| BA | `requirements` | 01 需求（F / REQ / AC） | QA（`verify`）重算覆盖关系，需求意图是否正确只能由用户确认 | [§5 用户确认](#5-用户确认--askuserquestion-规则) |
| 架构师 | `system-design` | 02 设计、04 任务（T 编号、修改点与检查点） | QA（`verify`）重算设计与任务的一致性 | [§5 用户确认](#5-用户确认--askuserquestion-规则) |
| 开发 | `dev-workflow` | 代码、完成门证明 | QA（`verify`）验收实现，完成门重算放行条件 | [§5 用户确认](#5-用户确认--askuserquestion-规则) |
| QA | `verify` | 03 用例、05 测试报告、`verify-report.md`、`readiness-report.md` | 用户（无独立复算方：完成门、`health-lint` 都不复算这些结论） | [§5 用户确认](#5-用户确认--askuserquestion-规则) |

### 委托边界

- `task/delegation-scope`：怎么算合格的委托，只在这里写。keel 规定派什么、给什么输入、交回什么、谁验收，不规定用哪个工具派、派给哪个模型。
  - 被委托方在独立的上下文里做，收到[握手输入](#最小握手协议)，只做给定范围，不扩展任务边界，按 yaml-summary-v1 交回；做卡的执行者交回[交卡字段](../dev-workflow/references/executor-mode.md#交卡消息字段)。
  - 派活方式依次取：用户或项目指定的方式 → 客户端自带的子代理。
  - 两种都没有时不算委托，由当前会话依次做：每步按该角色读输入、写产物，独立上下文、握手和只收摘要都不适用。
  - 当前会话依次做时，验收和审查 ⛔ 不由写产物的同一个会话做：停下说明缺独立的验收方，交用户决定。
  - 派活方式不改变确认点、`partial` 停下和台账写权。
- `task/yaml-summary-required`：被委托的 keel 流程 skill 必须以 yaml-summary-v1 返回结果。
- `task/no-implicit-apply`：子 Agent 的 `next_recommended` 只表示建议，不代表编排层可自动执行下一步。
- `task/private-fields-in-details`：子 Agent 私有输出必须放入 `summary.details`，避免污染编排层通用字段。

### success / failed 判定

- `task/success-contract`：子 Agent `success` 至少表示输入已处理、要求的产物或检查已完成、没有未解除 `⛔`。
- `task/failed-contract`：子 Agent `failed` 必须在 `blockers` 写明失败原因和 recovery。
- `task/partial-contract`：存在环境限制、仅完成 dry-run、只完成部分范围或等待用户确认时，优先使用 `partial`。
- `task/interrupted-contract`：用户取消、上下文中断或工具执行被停止时，使用 `interrupted`，并在 `summary.details` 记录已完成范围。

### 最小握手协议

编排层调用子 Agent 前，应传入最小上下文：

```yaml
skill: <target-skill>
task: <明确任务>
mode: read | dry-run | apply | update
inputs: []
workspace_context: {}          # 可选，见 task/workspace-context
normalized_intent: {}          # 可选，见 task/intent-normalization
allowed_paths: []
expected_output: yaml-summary-v1
```

- `task/handshake-minimum`：`task`、`mode`、`inputs`、`allowed_paths`、`expected_output` 是推荐最小握手字段。
- `task/normalized-intent-shape`：`normalized_intent` 承载编排层归一化后的档位与授权，字段固定为：
  - `ceremony`: `少确认` | `默认` | `逐步确认` —— 交互详略
    - 少确认免确认不免交代：本该问用户、因少确认改由 agent 自定的取舍（岔路、默认值、类型选择），逐项写明「选了什么 + 依据」，进最终确认摘要和产物显眼处；⛔ 不得静默。写在哪由各 skill 定
  - `review_profile`: `fast` | `guarded` | `audit` | `move` —— 组审查深度
  - `unattended`: `true` | `false` —— 用户是否明确授权无人值守（缺省 `false`）
  - `granted_scope`: 一句话记录用户授权了什么，供 `task/consent-at-action` 判定「是否超范围」
  - 持久化位置：随批量检查点一同保存（`docs/devdocs/.batch-checkpoint.json`，见 [dev-workflow 检查点文件](../dev-workflow/references/task-orchestration.md#检查点文件)），续做时原样恢复，⛔ 不重新推断。
- `task/workspace-context`：**编排层**在流程开头调一次 `/workspace-topology inspect`，把返回的 `workspace-context.v2` 经本字段下传（`mode`（`inline` | `shell` | `linked`）/ `workspace_root` / `docs_dir` / `code_roots` / `missing_code_roots` / `capabilities`）。被委托 skill 从此字段读代码根与 docs 根，**不自行读取声明文件、不解析 `.gitmodules`**。三种 mode 下 `code_roots` 元素形状一致（`name` / `path` / `declared_path`，`path` 为解析后的绝对路径），**调用方不分支**。`missing_code_roots` 非空表示有声明了但解析不到的代码根，⚠️ 报告即可、不阻塞。字段缺失（用户单跑原子 skill、无编排层）时按 `inline` 缺省并 ℹ️ 提示。契约见 [../workspace-topology/SKILL.md](../workspace-topology/SKILL.md)。
- `task/mode-honored`：子 Agent 不得越过传入 `mode`；`read` / `dry-run` 不得产生写入（登记的例外见 `dry-run/default-non-mutating`）。
- `task/intent-normalization`：**档位与授权类偏好词不作为用户必须打对的语法**（`--fast` / `--deep` 一类）。用户以自然语言表达意图，由**编排层**归一化后下传：
  - 档位与授权归一化限于 `task/normalized-intent-shape` 的字段集。
  - 归一化结果写入本握手，**子 Agent 只读归一化字段，不得自行解读用户原话**；这类原话不下传。用户口述的需求不在此列：原话逐字放进 `inputs`，注明是来源材料
  - 歧义**只问一次**，答案落盘并随断点恢复一同持久化；反复追问等价于把记忆负担改成对话负担
  - ⛔ **授权不可由模型自行升格**。「跑快点」不等于授权无人值守提交；缺省取最保守档
  - keel CLI 和脚本的参数是工具接口，不受本条约束
  - [`task/roles`](#角色与验收) 中的四个角色 skill 对用户和内部调用都不设阶段 / 维度 flag。直接调用时，根据用户原话和 devdocs 状态（01～04 是否齐备、有无代码提交、任务台账状态）判断阶段，执行前报出选择与依据，拿不准按 [`confirm/route-proposal`](#流程走向判断) 提议，由用户裁定。
  - 内部调用由调用方按上述规则选阶段并说明依据，把阶段写进握手 `task`（如「对 T-03 做任务级验收」或「回扫设计」）。`pipeline` 场景名仅作内部路由，用户可用自然语言触发。keel CLI 子命令照旧。
- `task/consent-at-action`：**超出用户已授权范围**的不可逆 / 外发 / 降低验证强度 / 写入版本控制的持久决策，一律在**动作发生的那一刻**确认，不依赖入口 flag。
  - ⛔ 判据是**范围**不是动作类型：用户授权「无人值守跑完」时，提交代码就是被授权的工作本身，不重复确认（与 `confirm/no-need-explicit-request` 一致）；而把「这次先别管」记成以后都不再提醒，是**授权范围外**的持久决策，必须当场确认。
  - 入口处的一个词不能替代就地确认——它反映不了用户看到中间结果后的判断，也覆盖不了执行中途才暴露的不可逆性。
- `task/blocker-propagation`：子 Agent 返回 `failed` 或含 `⛔` blocker 时，编排层必须停止对应分支并 surface recovery。

## 4. FUTURE 执行状态标注规范

### 标注语义

| rule_id | 标注 | 语义 | 是否阻塞当前运行 |
|---|---|---|---|
| `future/state-future` | `[FUTURE]` | 已声明但执行接口或 runtime 逻辑尚未落地 | 不得被当作已可执行能力 |

### 使用规则

- `future/no-runtime-assumption`：`[FUTURE]` 不阻塞阅读 spec，但阻塞实际调用；调用时应 fail-safe 或提示执行逻辑待落地。
- `future/no-live-path-cost`：`[FUTURE]` 只许表示能力边界（本 skill 不做这件事）；⛔ 不许表示待建工程，「入口已声明、逻辑待落地」只有现在做或删掉入口两个去处。依据见 keel 仓的 `docs/architecture.md`「共享约束设计依据」。

## 5. 用户确认 / AskUserQuestion 规则

### 必须确认

- `confirm/destructive-change`：删除、覆盖、重命名、移动文件或其他不可逆操作前，必须使用 AskUserQuestion 或等价用户确认。
- `confirm/cross-boundary`：跨阶段、跨 skill 职责边界、跨目录边界或跨 allowed paths 的写入，需要用户确认。
- `confirm/restructuring`：realign 的 restructuring 差距必须展示 before/after 并逐项确认。
- `confirm/ambiguous-input`：输入模糊且会影响编号、范围、设计方向或迁移策略时，必须确认。
- `confirm/multi-active-candidate`：存在多个 active 候选、多个可用需求文档、多个归类目标或多个迁移分支时，必须让用户选择。

### 不需要确认

- `confirm/no-need-small-recoverable`：小范围、可恢复、已在用户明确请求范围内的文档补齐，可不额外确认。
- `confirm/no-need-readonly`：只读扫描、dry-run 报告、缓存命中展示不需要确认。
- `confirm/no-need-explicit-request`：用户已明确要求执行且操作可恢复、范围清晰时，不重复询问同一授权。

### headless 模式

- `confirm/headless-fail-safe`：无交互能力时，遇到必须确认项不得默认继续；应返回 `partial` 或 `failed`，并列出待确认问题。
- `confirm/headless-report`：headless 输出必须包含可复制给用户的问题、选项、默认安全行为和 recovery。
- `confirm/no-assumed-consent`：沉默、超时或缺少 AskUserQuestion 工具不等于用户同意。

### 流程走向判断

- `confirm/route-proposal`：决定流程走向的判断（升降档、转路由、跳过或退回环节）由模型提议并附依据，在所属 skill 的确认点（含最终确认摘要）由用户裁定；⛔ 不得用条数、行数、比例等计数规则代替判断。该处没有确认点（无人值守、headless，或 `ceremony=少确认` 免掉了这一步的确认；少确认保留的确认照常是确认点）时取更保守的一侧——拿不准是否命中更重一档的信号就取更重一档——并按少确认免确认不免交代（`task/normalized-intent-shape`）写明选择与依据；这类判断不属于 `confirm/headless-fail-safe` 的必须确认项，不因此返回 `partial`。

### 怎么问（不只是何时问）

以上规则管**何时**必须确认，本组管**怎么呈现**——否则确认发生了，用户仍然拿不到能决策的信息。

- `confirm/plain-options`：**选项必须让没有本次对话的人看懂，且每个选项必须写「不选它会怎样」。**

  | 要求 | 反例（本仓真实发生） |
  |---|---|
  | ⛔ 不用只在本次推理中出现过的词 | 「制品型需求 vs 行为型需求」——用户没有这套词汇表；他自己给的「非编码类任务」既准确又好懂 |
  | ⛔ 不用内部术语代替解释 | 「消费方计数边界过窄」「声明层与执行层不一致」 |
  | **每个选项写具体后果**，具体到能感知 | ✅「会把正常完成的审查判成截断，白重跑一轮」<br>❌「存在健康度风险」 |
  | 先给结论再给依据 | 用户问「能不能工作」，第一句必须是「能」或「不能」 |

  > **判据来自 [文档组织原则 5](../standards/references/documentation.md)**：写的人当时全知全能，看不出哪些词需要解释；**AI 每次都是「当时全知」的那一方，所以这个问题会系统性恶化，没有任何环节会让写的人自己发现**。该原则只管文档，本条把同一判据搬到**交互通道**（AskUserQuestion 与给用户的答复）。
  >
  > ⚠️ **一个说法自相矛盾时（例：「非编码类任务被强制走 TDD」），先怀疑自己的框架，⛔ 不要当成待办记下来。**

- `confirm/scope-inflation`：**改动面超出用户诉求一个数量级时，必须停下来确认，⛔ 不得先做完再汇报。**

  判据（任一命中即停）：

  | 信号 | 例 |
  |---|---|
  | 实际改动面明显超出用户点名的范围 | 用户说「改 `system-design` 一条硬约束」，实际在改几十个文件 |
  | 为满足诉求而**新造概念** | 先列出现有字段 / 状态 / 编号并逐个排除，排除不掉才造 |
  | 症状被升级成「体系缺少某个一等公民」 | 用户描述的是一处挂靠失败，不是缺少一等公民 |

## 6. 只读 / dry-run 规则

### 只读边界

- `readonly/no-source-mutation`：标称只读的 skill 不得修改业务源代码、keel 主链路产物或用户未授权文件。
- `readonly/codebase-insight`：retrofit 的只读盘点阶段只读分析代码库；生成 `docs/codebase-insight.md` 是它自身的输出，不等同于修改被分析代码。
- `readonly/violation-handling`：只读模式中发现需要写入时，必须停止写入，改为输出建议、diff 草案或 `⚠️ 必须确认`。

### dry-run / apply 命名

- `dry-run/default-non-mutating`：`--dry-run` 表示只输出计划、影响范围、风险、待确认项，不写文件。
  - 登记的例外只有一条，⛔ 不外延到任何业务文档：**工作区声明**——`/workspace-topology inspect` 只在 [legacy 兼容](../workspace-topology/SKILL.md#legacy-兼容) 表「都没有」一行的情形下问用户一次并落声明；其余情形（含只有 legacy 字段）零写入。
- `dry-run/apply-mutating`：`--apply` 表示执行已确认的变更；若存在不可逆或跨边界动作，仍需确认。
- `dry-run/fix-default`：自动修复类命令默认应先 dry-run，只有明确 `--apply` 才写入。
- `dry-run/report-required`：dry-run 输出必须足以让用户判断是否 apply，至少包含目标文件、操作类型、风险或不可自动项。

### 差异提示

- `readonly/difference-generated-artifacts`：部分“只读分析”skill 会写入自身分析产物；引用本文时需区分“不改被分析对象”和“完全不写文件”。

## 7. 恢复方式（Recovery）格式规范

### 适用范围

- `recovery/blocker-required`：每个**门控**（`⛔ 禁止继续`）必须附 recovery；**禁令**形式的 `⛔` 不受此条约束（判据见 §1 `gate/two-senses`）。
- `recovery/confirm-required`：每个 `⚠️` 必须附 recovery 或确认路径。
- `recovery/advice-optional`：`ℹ️` 可附后续动作，但不要求。

### 最小字段

| rule_id | 字段 | 要求 |
|---|---|---|
| `recovery/action` | 动作 | 说明解除阻塞的具体操作。 |
| `recovery/owner` | 执行者 | 说明由用户、当前 skill、编排层或后续 skill 执行。 |
| `recovery/evidence` | 验证 | 说明完成后如何确认阻塞已解除。 |
| `recovery/next-step` | 下一步 | 说明解除后从哪里继续。 |

### 模板

```markdown
⛔ 禁止继续：<阻塞事实>
恢复方式：
- 动作：<具体修复/补充/确认>
- 执行者：<用户 / 当前 skill / 编排层 / 后续 skill>
- 验证：<命令、文件、检查点或确认结果>
- 下一步：<解除后继续的 skill、阶段或命令>
```

```markdown
⚠️ 必须确认：<待确认问题>
恢复方式：
- 用户选择：<合法选项 A/B/C>
- 默认安全行为：无确认时保持只读或停止写入
- 下一步：按用户选择执行对应分支
```

- `recovery/no-vague-fix`：不得只写“修复后继续”“联系用户”等泛化恢复方式；必须让下一位 Agent 能执行或转述。
- `recovery/link-to-source`：若 recovery 依赖详细规范，应链接到对应 `references/*.md`，不复制长篇内容。
- `recovery/inline-shorthand`：**规范文件**（SKILL.md / `references/*.md` / `templates/*.md`）的短门控条目允许**行内或紧邻下一行**的 `恢复方式：<具体动作>` 单字段简写（动作仍须满足 `no-vague-fix`）；**运行时输出**（⛔/⚠️ 触发的阻塞报告、yaml-summary `blockers` 字段）禁用简写，必须使用上方完整模板（四字段）。两种形态不互替。

## 8. realign / spec_version SSOT 引用

### 最小共性

- `realign/policy-reevaluation`：realign 表示规范升级后的 policy re-evaluation，不等同于中断续做。
- `realign/frontmatter-source`：A/B 类产物通过 frontmatter 的 `spec_version` 与 skill 当前常量比较来识别 legacy / drift / current / ahead，判定由 `health-lint --report drift` 给出（规则见 [查询模式](../pipeline/references/health-lint-implementation.md#查询模式)）。
- `realign/current-constant-location`：当前 `spec_version` 常量放在各 skill 的 `references/realign.md` 顶部“当前 spec_version”小节。
- `realign/upgrade-notes-location`：旧版怎么补到当前版，写在各 skill 的 `references/realign.md`。
- `realign/no-business-rewrite`：realign 只补齐规范结构差距，不新增或修改业务内容。
- `realign/idempotent`：二次运行无新差距应 no-op。

### spec_version bump

- `realign/bump-required-structure`：修改模板必填章节、字段、结构或硬校验规则时，必须 bump `spec_version`。
- `realign/template-frontmatter-minimum`：A/B 类产物的 frontmatter 由 `keel doc new` 的骨架给出，最小字段为 `spec_version`；字段语义以本条为权威，不在模板里重复解释。
- `realign/no-bump-copyedit`：仅改文案措辞、参考链接、交互步骤顺序时，不 bump。
- `realign/bump-sync-three-places`：bump 时同步更新 `references/realign.md` 当前常量、升级说明、模板 frontmatter 示例。常量与产物出处一致由 `skill/spec-version-sync` 检查；升级说明仍按本条手动补。
- `realign/restructuring-confirm`：restructuring 级差距必须 AskUserQuestion 逐项确认。

### 升级入口统一

- `realign/single-entry`：用户发起回扫只从编排层进：pipeline 管整仓规范回扫与健康回扫，pipeline 功能流程按 F、bugfix 按 BUG 定向对齐。不以 flag 形式暴露。
- `realign/scope-enum-authority`：scope 枚举白名单与执行接口指针位于 `skills/pipeline/references/realign.md` § 回扫范围；新增 scope 须同步各 skill 的升级说明；当前白名单：`spec` / `health`。
- `realign/no-direct-user-call`：各 skill 内部的回扫子动作（如 pipeline 在握手 `task` 中请 system-design 回扫设计，见[回扫细则](../system-design/references/realign.md)）属编排实现细节，原子 skill 的回扫只接握手 `task`，不作为用户面入口。

### 指针

- `realign/shared-contract-pointer`：跨 skill realign 共性见 `skills/pipeline/references/realign.md`。
- `realign/skill-specific-pointer`：各 skill 细则见 `skills/<skill>/references/realign.md`，本文不复制具体矩阵。
- `realign/health-execution-pointer`：见[健康回扫执行接口](../pipeline/references/realign-scope-health.md)。

## 9. 分层记忆原则（决策 / 执行 / 数据三层分离）

keel 的"记忆"分三层，**原则上不应混写进同一文件 / 章节**：

| 层 | 内容 | v1 落点（权威位置） |
|----|------|--------------------|
| 决策层 | 为什么这么定（取舍、约束、ADR） | `02-system-design.md` 与 ADR 记录 |
| 执行层 | 现在做什么、做到哪（任务、状态） | `04-dev-tasks*.md` |
| 数据层 | 可追溯的事实（编号、链路、矩阵） | `state/`、`records/` 里的记录（追溯用 `keel trace`） |

三层分离靠人工审查把关，不做自动检测：审查时发现某文件同时承载两层以上内容，提示拆到对应层；超体积由 keel K4 当场拦；`design/adr-only-revision` 脚本未实现，只作人工审查判据。

## 需求随分支走

一个需求一条分支：需求级文件（`state/`、01–04 等，寿命见 [devdocs-layout.json](devdocs-layout.json) 的 `lifetime`）只活在这条分支上，收尾时删除；项目级文件（`records/`、基线等）随合并进主分支。不满足条件时命令会拒绝并列出原因，照着处理后重跑。

- `req/lifecycle`：命令均为 `.keel/bin/keel …`。

  | 步 | 做什么 |
  |---|---|
  | 1. 开始 | 从主分支开分支，要和别的需求并行就同时建 worktree；`req start --title "<标题>" [--code <仓名>=<分支>]…`，然后先提交 `state/meta.json`，再开子 worktree |
  | 2. 开发 | 分析、设计、拆卡、编码都在这条分支上 |
  | 3. 收尾准备 | 在需求分支上依次做，全部提交：① 没做完的事转暂缓项，再取消对应的卡；② `git merge` 把主分支合进来，合进来的代码还没测过（拿不准也算）就重跑测试，失败交 dev-workflow 修好；③ 刷新 `00-baseline.md` 和 `docs/codebase-insight.md`（没有的不新建），新决策[登记成 ADR](../system-design/references/adr.md#登记)；④ 可复用的经验写进 `patterns/`，长期要用的写进 AGENTS.md；⑤ 代码在别的仓的，先合进该仓的主分支 |
  | 4. 收尾 | `req close`，有目标的从标准输入给功能日志，没有目标的（只修缺陷）用 `< /dev/null`。它删除并暂存需求级文件，由会话提交 |
  | 5. 合入 | 在检出主分支的地方合（`git worktree list` 看），没有别处检出就在本检出切过去；普通合并，不 squash；删 worktree |
  | 放弃 | 整个需求不做了，分支不合并：在检出主分支的地方跑 `req abandon <分支> --reason "<原因>"`。它写功能日志，列出该分支新增的 BUG、ADR、暂缓项；用户要带回的，用同一条命令加 `--keep <编号>…` 重跑。`patterns/` 不在清单里，先确认主分支上这个目录没有没提交的改动，再用 `git diff --no-renames --name-status <主分支>...<分支> -- docs/devdocs/patterns` 列出这条分支动过的：`A` 且主分支上没有同名文件的，要的用 `git checkout <分支> -- <文件>` 取回；其余的由用户决定怎么并，并好后和引用它的记录一起暂存、提交。写入的文件由会话提交；有单独 worktree 的，带回完就删掉 worktree，需求分支留着，由用户决定何时删 |

  各步由谁做、功能日志写什么、被拦怎么办，见 [pipeline § 收尾需求](../pipeline/SKILL.md#收尾需求)。

- `req/from-main`：新需求只从主分支开。从另一个需求分支开，会带进对方没合入的代码，对方收尾后再合主分支还会冲突。
- `req/merge-not-rebase`：需求分支刷新主分支用 `git merge`，⛔ 不用 rebase：卡上登记的提交号会失效。
- `req/writers`：需求级记录只能在 `state/meta.json` 登记的需求分支上写。在子 worktree 里被拒 → 到提示给出的 worktree 执行，或交给那里的会话；在主分支上被拒 → 先开始需求。BUG、ADR、暂缓项是项目级记录，任何分支都能写。
- `req/code-repos`：代码在别的仓时，`--code` 登记该仓的需求代码分支，不给就按需求分支同名找；`init --code-main <仓名>=<分支>` 登记该仓的主分支（已初始化的项目也能补），收尾时按它查代码是否已合入。仓名须在 `workspace:` 声明里。各拓扑的分支开在哪见 [protocol.md § 8](../workspace-topology/references/protocol.md#8-需求分支与-worktree)。

## 并行工作区（git worktree）

多 agent 并行做卡、同时推进几个需求、手上的活没收尾又要插一个修复时，用 git worktree 隔离。每个需求一个 worktree；同一需求里并行的卡，各开一个子 worktree。worktree 是来源仓的另一份检出，和拓扑（inline / shell / linked）是两个维度，不是第四种模式。本节是唯一出处。

- `parallel/roles`：并行做卡时，**派单会话**在需求分支的 worktree 里，唯一写该需求的 `docs/devdocs/`，负责派单、合并、登记，不在那里另行开发；**工作会话**在子 worktree 里只写代码和测试，交回 sha。
- `parallel/source`：子 worktree 从该仓的需求代码分支开，合回同一分支。一张卡涉及几个仓就开几个。
- `parallel/place`：默认 `<主检出>/.worktree/<应用>-<分支>`（`/` 换 `-`；应用 = 代码根 name，inline 的写法见 [workspace-topology](../workspace-topology/SKILL.md#inspect)），`.worktree/` 须在 `.gitignore` 里；放仓外也可以。建删直接用 `git worktree add / remove`，⛔ 不加 `--force`、不 `rm -rf`；清单看 `git worktree list`，⛔ 不另记。做卡的分支名写卡的短名，⛔ 不写卡号（合并信息会带进提交历史），谁在做哪张卡从 `git worktree list` 看。
- `parallel/context`：`workspace_context` 里 `code_roots[].path` 填本会话要用的 worktree 路径；给工作会话的 brief 写明卡号、「你是 T-N 的执行者」、用 `dev-workflow`，以及需求 worktree、各仓的子 worktree 与分支、基点、合回的分支、要避让的共享资源（端口、数据库等，worktree 不隔离这些）。
- `parallel/dispatch`：同时派出的卡取 `task list --ready` 的结果（判据见 [`keel/read`](#keel-工具)）。合并按交卡先后，不另排序；两张卡改了同一处时由合并暴露冲突，解完按 `parallel/merge` 验证。
- `parallel/merge`：合并工作分支用 merge 或快进（合进文档仓的需求分支直接 `git merge`，不加 `--ff` / `--ff-only`：快进不经过检查），⛔ 不 squash（登记的 sha 会失效）；合并后在需求代码分支上跑本卡的测试，再登记、改状态。
- 以下由工具保证，规格不再展开：没合入的卡标不了完成（[§ 完成门](#完成门工具检查)「已合入」）；有未提交内容的 worktree，`git worktree remove` 自己会拒；`.worktree/` 未忽略由拓扑检查告警，误提交由裸 gitlink 检查拦下。

## 10. 工作区拓扑（inline / shell / linked）

> 本节**仅声明跨 skill 共性与指针**。完整协议正文、入口与迁移手册归 [workspace-topology](../workspace-topology/SKILL.md) —— 该维度是**仓库级事实**，不是 keel 事实，故不住在本文。

- `workspace/single-entry`：工作区拓扑的唯一入口是 `/workspace-topology`（`inspect` / `reconcile` / `migrate`）。
- `workspace/default-inline`（id 沿用历史命名，语义已反转）：**`inline` 不是兜底默认，它需要正面证据。** 无声明时**问用户**定出 `mode` 与代码根（见 [workspace-topology/SKILL.md § 无声明时：问，不猜](../workspace-topology/SKILL.md#无声明时问不猜)），答案落声明后不再问。⛔ 不做自动判定——仓库形状是产品决策。已落声明的项目行为完全不变。
- `workspace/context-over-declaration`：需要代码根路径或 docs 根的 skill 从握手的 `workspace_context` 读（见 §3 `task/workspace-context`），**⛔ 不得自行读取声明文件或解析 `.gitmodules`**。例外只有 keel 工具：它在命令行里跑、拿不到握手，完成门自己读声明的 `mode` 与 `code_roots`。
- `workspace/pointer`：协议正文（校验全表、零污染、N+1 仓提交、gitlink 排除）见 [workspace-topology/references/protocol.md](../workspace-topology/references/protocol.md)；迁移与故障处置见 [references/migration.md](../workspace-topology/references/migration.md)。

## 编号与验收义务（跨 skill）

编号的前缀与格式以 [`keellib/ids.py`](scripts/keellib/ids.py) 为准，编号由工具在写入时分配。

### 义务按档计算

AC 的 `档`（字段 `tier`）决定执行与覆盖义务，与 REQ 的类型无关；各 skill 只引用本节，⛔ 不各自写豁免。

| AC | `档` | 执行与证据 | 03 覆盖率 |
|---|---|---|---|
| 行为型（有可写测试的逻辑，含性能优化、重构） | 空 | TDD 红绿 | 计入 |
| 制品型（非编码：改配置、资源、元数据、文案、权限等） | `可执行` / `人工` | 按下文「质量地板」第 4 条取证 | 不计入 |

- 设计与测试义务只来自档为空的 AC：02「每个 F 对应模块或接口」、03「每个 AC 至少一个测试」、`verify`（运行与验收）的未覆盖报告，只对含行为型 AC 的 F 和行为型 AC 生效；全部 AC 都带档的 F 不要求设计模块和测试编号。
- 带档 AC 显式引用了测试编号的，`verify`（运行与验收）照旧执行这些测试。
- ⛔ 不按用什么工具验证分类：是行为需求就写行为型 AC，是非编码需求才写带档 AC。也不因为能自动化就把人工判据升格成新的测试类型。

### `M` 标识登记

`M-N`（里程碑）把多个目标分成可交付的段，一段做完停下来由用户实际使用验证，通过才进下一段。目标的 `milestone` 字段指向它；按需求规模决定用不用，不划分时全流程行为与没有 M 完全一致。`requirements` 划分，`dev-workflow` 分段执行与停点。

⛔ M 只是组织标签：不进 `F → REQ → AC` 链和覆盖率，不是执行单元（没有 `M-N` 任务指定符）。`verify`（开发就绪）只检出跨段反向依赖（前段的卡依赖后段的卡）并提示重划，⛔ 不自动兜底；其他 skill 不对它作判断。

## review_profile 与 review_pending(dev-workflow 核心,跨 skill SSOT)

### review_profile 四档

每张卡只过质量地板与完成门，不逐卡审查；审查在审查组（[dev-workflow §审查组](../dev-workflow/SKILL.md#审查组)）满足[触发条件](../dev-workflow/references/verification-flow.md#触发)时集中做一次。档位只决定组审查的深度：

| 档 | 组审查 |
|----|------|
| fast(默认) | 组内全是 fast：只做 verify（运行与验收） |
| guarded / audit | 组内有任一张：verify + 异种模型外审 |
| move | 不进组审查；Commit 1 后直接已完成，由完成门检查纯移动 |

move 判定不过 → 升 guarded。判定规则见 [verification-flow.md §move 档](../dev-workflow/references/verification-flow.md)。

> 档位绝不降低质量地板。层级标签 🔴🟡🟢⚪ 是风险分类器的输入信号之一，不是流程开关。

### 质量地板(5 条,所有档恒定 inline,不可协商)
1. 绿验 `skipped/todo=0`
2. Commit T 之后测试冻结（实现不得改测试，疑似测试有错停下问用户）；行为卡的测试在旧代码上应失败，表征测试与 move 卡应全绿
3. 声称 vs 实际 diff 一致
4. **每条被本任务满足的需求至少 1 条独立证据**(不能只靠实现代码自证;无则显式豁免)：
   - 行为型 `AC`（档为空）→ 独立行为证据(测试 / UI 实测截图 / 显式豁免记录)
   - 制品型（带档 AC）（`档 = 可执行`）→ **验证命令红→绿两次实际输出**
   - 制品型（带档 AC）（`档 = 人工`）→ **人工核对留证**：谁、何时、观察到什么。⛔ 不接受「已检查」三字
5. 开发按[运行与验收](../verify/references/run-and-accept.md)执行后置受影响测试

### 完成门（工具检查）

`task set <id> --status 已完成|review_pending` 写入前，以及给已完成的卡补登记提交时，keel 检查该卡登记的提交。任一不过 → 退出码 1、文件不变，报错里写明原因与出路。本节是完成门的唯一文字真源；判定细节以工具为准（`keellib/donegate.py`）。

| 检查 | 何时查 | 要求 |
|---|---|---|
| 有测试提交 | 每次 | 没有 `kind=test` 提交时，须登记 `test_exempt_reason`（`task set <id> --test-exempt-reason "<原因>"`，用于无可测行为的卡），或为 `move` 档 / 探索模式；有测试提交时须有代码提交 |
| 测试先于代码 | 登记了 `kind=test` 的提交 | 同一仓里每个代码提交之前都有测试提交，没有测试提交的仓（如配置仓）不查；⛔ 不压缩合并（测试与代码是同一个 sha 即被拒） |
| 测试冻结 | 同上 | 测试提交之后不再改它带的测试文件；两个测试提交之间没有代码提交时，后一个可改前一个的测试 |
| 纯移动 | `review_profile=move` 且目标状态为 `已完成` | 登记了代码提交，且 `keel move-check` 判为纯移动；含逻辑改动 → 改 `--profile guarded` |
| 注错记录 | 登记了 `kind=test` 的提交 | `--record` 指向已存在的 `docs/devdocs/audit/<id>/`，路径从项目根算起（只查有记录，查不了是否真做） |
| 已合入 | 登记了提交 | 都已在该仓的需求代码分支上（[`req/code-repos`](#需求随分支走)），与仓库当前检出哪个分支无关。没合入 → 合并进去，⛔ 不 squash |

- 测试文件按 `keellib/donegate.py` 的 `TEST_DIRS` / `TEST_PATH_PATTERNS` 识别。测试提交里的其他文件（必要的骨架）不冻结；一个测试文件都识别不出的测试提交 → 被拒。
- 仓名按 `workspace:` 声明找目录（linked 的代码根可在项目外，只跑只读 git 命令）；声明的路径失效 → 拒绝并提示 `/workspace-topology reconcile`，⛔ 不退到同名目录。
- sha 失效按工具报错处理。
- ⛔ 不提供跳过开关；误拦的出路是升 `guarded`。

### review_pending(任务状态)
- 含义：fast/guarded/audit 任务代码已提交(Commit 1 已落盘)，所在审查组尚未审完，**状态 ≠ 已完成**。`batch` 即审查组（有 F 为 F 编号，无 F 为本卡编号，由工具按 `refs` 推出）。
- 与 `EXT_UNRESOLVED` 独立：后者是"审过但未通过 / 未放行阻塞态"，`review_pending` 是"尚未审，已提交待组审查"。
- 写入按 [ledger/state-writers](#任务台账协议流程状态的唯一载体跨-skill-字段语义) 处理，无权时交回派你的会话。命令为 `.keel/bin/keel task set <id> --status review_pending`。⛔ 不写 commit 尾注——主体是任务不是 commit。
- 组审查按[触发条件](../dev-workflow/references/verification-flow.md#触发)发起，用户也可经 `verify`（清审）发起，走同一套。无 Blocker 才转 `已完成`，其余情形见 [组审查](../dev-workflow/references/verification-flow.md#组审查)。

### 独立审查状态机枚举（canonical 值域；跨 skill 协议）

| 枚举 | 值域 | 放行态 | 语义 |
|------|------|--------|------|
| `ext_review_state` | `EXT_REVIEWED` / `EXT_UNRESOLVED` / `EXT_BLOCKED` | `EXT_REVIEWED` | 组审查中异种模型外审的结果；UNRESOLVED=未通过或 L2 证据缺失，BLOCKED=没有可用的异种外审方 |

- `enum/no-extension`：消费方（verify / adversarial-review / dev-workflow 全部 references）不得扩展枚举值或私有化语义。
- `enum/no-skip-channel`：**审查不提供跳过通道**。
- `enum/non-pass-blocks`：非放行态的卡转不了 `已完成`，由工具拦；没过就保持 `review_pending`。
- 判定规则（真值表/优先级/L2 证据协议/降级链）为**执行细节**，权威见 [adversarial-review](../adversarial-review/SKILL.md)；本节只锁定值域与放行语义。

### 任务台账协议（流程状态的唯一载体；跨 skill 字段语义）

- `ledger/state-writers`：按字段性质划分写权，无论是否并行。
  - **定义类字段**（建卡取号、标题、引用、依赖等）不收口，沿用各 skill 现行规则，包括 `task add`（从标准输入读 JSON，`refs` 写 AC 或 BUG；派生卡带 `derived_from`）、改正文的 `keel set <id>` 和只改定义的 `task set`（如 `--depends`）。
  - **状态类字段**（`status`、`commits`、`review` / `ext_review_state` 等）及 backlog 状态、`migrate` 只由两方写：① **顶层会话**（用户直接对话的会话，含单跑角色）；② **驱动 `dev-workflow` 的会话**，限本批任务，涵盖 [dev-workflow §任务台账](../dev-workflow/SKILL.md#任务台账流程状态的唯一载体) 的全部开发期写入，与提交交错执行；走简单流程的 `bugfix` 会话同此，限这次交给它修的 BUG 及其卡。能写的位置见 [`req/writers`](#需求随分支走)。
  - 其余被委托的角色子代理不写状态，把待迁移内容写入 yaml-summary-v1 的 `summary.details`，交回派它的会话，交回待落账状态不改变子代理自身的 `status`。接收方也无权时逐级上交，直到①或②落账。`dev-workflow` 派出做卡的子代理不写台账。例如 `pipeline` 委托 `dev-workflow`，后者中途调 `verify` 清审，`verify` 将结论交回驱动 `dev-workflow` 的会话，由它在清审通过后把上游任务从 `review_pending` 转为 `已完成`，再续跑。
  - 各角色仍在 `allowed_paths` 内写自己的 `docs/devdocs/` 产物，并行做卡时按 [`parallel/roles`](#并行工作区git-worktree)。

⛔ **流程状态不写 commit 尾注。** 批次 ID、降档理由、豁免登记的语义主体是任务不是 commit。

状态与下列字段存于 `docs/devdocs/state/tasks/`，只经 `.keel/bin/keel task …` 写入（见 [§ keel 工具](#keel-工具)）。字段与取值见 `.keel/bin/keel schema task`，取值、条件必填与长度由 K5 保证，被拦时按提示处理。下表只写工具不判定的部分：何时写、什么意思。

| 字段 | 何时写 | 语义 |
|---------|------|------|
| `commits` | Commit T、Commit 1 落盘后由驱动会话登记：`task commit <id> <repository>@<full-sha> --note "<一句话>"`，可多条 | 测试提交加 `--kind test`；完成门据此检查顺序与冻结（见 §完成门） |
| `batch` | 不用写，工具由 `refs` 推出 | 审查组，见上方 review_pending |
| `test_exempt_reason` | 无可测行为的卡标完成前 | 免测理由，完成门据此放行无测试提交的卡 |
| `ext_review_state` | 组审查做了外审时 | 由 L2 yaml 派生；只有 fast 卡的组留空 |
| `skip_trace_reason` | 单任务 `task set --skip-trace-reason` | 暂缓后置追溯校验的原因（测试照跑，暂缓后仍须补跑） |
| `exploration_mode` | 探索模式 | `true` + 证据/豁免原因登记 |
| `profile_downgrade_reason` | 带理由降档时 | 降档理由（升档不需要） |
| `superseded_by` | ADR 推翻决策、回填受影响任务卡时：`task set <id> --superseded-by <ADR 编号>\|T-<N>` | 本卡已失效；工具拒绝它转「进行中」或进 `--plan` 队列，错误信息给出 (a)/(b) 出路 |
| `cancel_reason` | 卡不做了：`task set <id> --status 已取消 --cancel-reason "<原因>"` | 了结而不删卡；依赖它的卡要改依赖或一并取消 |

> `commits` 失效时的处理见 [dev-workflow SKILL.md §任务台账](../dev-workflow/SKILL.md)；消费方：`/verify`（清审，按 `batch` 分组）、完成门。
>
> ⛔ **门控状态绑任务编号，考古索引绑 commit。** squash / rebase 改 hash 时 `commits` 失效（回到代码事实重建）；登记了 `kind=test` 提交的卡，完成门要读这些 sha，失效会挡住状态推进，出路见 [§完成门](#完成门工具检查)。

## 提交信息

- `commit/style`：提交信息沿用项目 `git log` 已有的风格（前缀、语言）；没有既定风格时用 Conventional Commits（`type(scope): subject`）。正文写为什么改；一次提交只做一件事。

## keel 工具

任务台账与 backlog 的状态由插件自带的命令行工具读写，规则由它当场执行。本节是调用方式、退出码与人工步骤的唯一出处；各 skill 只写自己用到的命令，并链接到这里。

- `keel/shim`：一律调用项目根下的垫片 `.keel/bin/keel`（会话启动 hook、`init`、`req start` 写入，每个 worktree 各一份）。目标 worktree 里没有垫片时（新开的需求 worktree、代码仓的 worktree），借文档仓里已有的：`<文档仓的检出>/.keel/bin/keel --root <目标 worktree> …`。字段与取值看 `.keel/bin/keel schema <类型>`，用法看 `--help`。没接入 keel 的普通项目没有垫片，直接调 `skills/shared/scripts/keel.py`：`keel use` 查看用户选没选 keel，`keel use yes|no` 更改。
- `keel/shim-missing`：整个文档仓都没有 `.keel/bin/keel`（从未初始化的项目除外，见 [pipeline § 开始需求](../pipeline/SKILL.md#开始需求)），或它报「keel 工具未就绪：缺 …」（退出码 4）→ 告诉用户 keel 工具未就绪及缺什么（可能原因：会话启动 hook 未运行、Codex 未在 `/hooks` 信任插件、缺 python3、插件已升级或卸载），⛔ 不手写状态文件。
- `keel/exit-codes`：`0` 成功；`1` 被门拦下或校验失败；`2` 用法错误；`3` 无法继续（未迁移、未初始化、不在需求分支上、完整性对不上、拿不到锁、内部错误）；`4` 垫片自检失败，见 `keel/shim-missing`。非 0 时按提示处理：提示只说哪里违反、怎么改。未迁移先跑 pipeline 的规范回扫；未初始化先在主分支上执行 `.keel/bin/keel init` 并提交。⛔ 不绕开工具直接改文件。
- `keel/gates`：
  - K1：`docs/devdocs/state/`、`docs/devdocs/records/` 只经工具写；子分支合进需求分支时带来 `state/` 的改动也会被拦，照报错保留需求分支的状态。
  - K2：`keel:generated` 标记之间的内容由工具从记录生成，⛔ 不手工编辑：01、03 与验收、重构、进度报告的生成区，整份 `04-dev-tasks.md`，以及内容多时自动按 F 拆出的 `-F-<N>` 分页。改记录就会跟着更新。
  - K4：`docs/devdocs/**/*.md` 体积分警告与拦截两档，常量与只警告文件见 [devdocs-layout「两类阈值的分工」](devdocs-layout.md#两类阈值的分工-不是同一件事)；被拦时按[拆分形态](devdocs-layout.md#拆分形态)拆。有生成区的文件只量手写部分；整份生成的文件只警告，说明单条需求太大，要拆需求。
  - K6：新建文件路径须在 devdocs-layout 清单登记，新分册须进主文件索引；只看新增文件，不查存量。
  - K7：论述型 md 的章节标记与标题由 `keel doc new` 建好，只写正文；标题缺失或被改、引用不存在的编号、项目级文档里出现需求级编号会被拦，提交与合并时查。必填章节为空提交时只警告，`req close` 拒绝。历史编号放进反引号。
  - K8：主分支上不许新增或修改需求级文件，提交与合并时查，删除不拦。直接提交被拦 → 撤出暂存区，改到需求分支上提交；合并被拦 → `git merge --abort`，在需求分支上收尾后再合并。平台上的合并不经过本地钩子，会话启动时报告主分支上的残留，由用户决定怎么处理。
  - 钩子：`keel git-hook install`（`req start` 会自动装）装 pre-commit、pre-merge-commit、commit-msg 和让合并必经钩子的 git 配置；编号提醒只警告不拦，规则见 [card-flow § 零 keel 编号](card-flow.md#零-keel-编号)；会话启动时缺装或版本旧了会提示补装。
  - K5：字段取值、条件必填、文本上限、依赖编号由工具校验，不可调。
- `keel/read`：现在处在哪个阶段、该做什么用 `.keel/bin/keel next`（只读）。读状态用 `04-dev-tasks.md`，或 `.keel/bin/keel task get <id>` / `task list [--status … | --ready | --plan [T 指定符…] | --cycles] [--fields …]` / `task groups [--status …]` / `backlog get <编号>` / `backlog list [--status …]`；缺陷、ADR、暂缓项的汇总表由 `.keel/bin/keel render` 生成到 `.keel/views/`，不提交。`list` 末尾附覆盖情况，有无法识别的条目时如实报告，⛔ 不静默漏计。`--ready` 只列可开工的卡：本身 `待开发`，且每个依赖都是 `review_pending` / `已完成`（同组的卡要等组齐才审，只认已完成会互相卡死）。`--plan` 给出目标的依赖闭包开工队列（已解开的依赖不入队，闭包有环、缺依赖、依赖已取消的卡、含失效卡或台账有坏文件时退出码 1；可给多个指定符）；`--cycles` 查全图依赖环（含已完成、已取消的卡），每个环分量一行（代表环 + 全部成员），有环或有坏文件退出码 1。`task groups` 逐组报参审成员编号（不含 `move`，与 `task diff` 同一选择；全是 `move` 卡的组也列，成员为空）、状态计数、未提交卡号与 `ready`（无 `待开发` / `进行中`、没有等待中的缺陷修复卡，且至少一张 `review_pending`）。
- `keel/human-only`：以下命令只能由用户执行，⛔ 模型不自行调用（hook 也会拒绝）。遇到时把命令原样交给用户，并说明：这一步只能由人在交互终端执行，另开一个终端，在项目根目录运行（Claude Code 的 `!` 命令没有控制终端，不可用）：
  - 手工解决状态文件的合并冲突，或用户确认工具报出的非工具改动合法：`.keel/bin/keel state accept`
  - 调低门档位：`.keel/bin/keel gate set <门> <warn|off> --reason "<原因>"`（K5 不可调）
