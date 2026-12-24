# 外部审查者集成与降级策略

## 目录

- 两种使用模式
- 概述
- 降级探测流程（skill multi-turn 模式专用）
- T1：codex CLI
- 失败分类（完整判据表）
- T1b：codex CLI · 备用计费后端
- T2：codex-mcp
- T3：Task 子 Agent
- agy CLI（第二个外部审查方）

## 两种使用模式

本文档的三级降级链（codex CLI → codex-mcp → Task 子 Agent）、yaml-summary-v1 契约、熔断/收敛评分协议被以下**两种模式**复用：

1. **Skill multi-turn 模式**（adversarial-review skill 自身）
   - 通过 S1~S6 完整协调流程运行（展示原始发现 → 逐条验证 → AskUserQuestion 接受/驳回循环）
   - 对外部审查输出做二次加工（解析、映射、AR-XXX 合成、收敛评分）
   - 适用场景：用户直接调用 `/adversarial-review` 做交互式审查

2. **dev-workflow embedded-headless 模式**（dev-workflow 组审查的外审）
   - 由 dev-workflow 驱动会话调度，按[选外审方](#选外审方本规则只写在这里)定审查方，不用 T3，不用 AskUserQuestion
   - 状态名用 `EXT_REVIEWED / EXT_UNRESOLVED / EXT_BLOCKED`；选择规则、调度契约与 L2 证据协议见文末 [§ embedded-headless 模式](#embedded-headless-模式dev-workflow-组审查)

两种模式共享本文档的 T1/T2 与 agy CLI 调用契约（embedded-headless 用指定的审查方时，用它自己的方式）和 yaml-summary-v1 字段语义（skill multi-turn 模式还另外使用 T3 作为兜底），**协调层互不依赖**：embedded-headless 模式不经过 skill S4/S5/S6 流程，直接消费外部审查的底层结果。

## 概述

对抗审查使用外部 LLM 作为独立审查者。外部审查方有两个：**codex**（三级降级链：codex CLI → codex-mcp → Task 子 Agent）与 **agy**（见文末 § agy CLI）。两方怎么并用、怎么对齐见 [cross-validation.md](cross-validation.md)；skill multi-turn 模式下两方都优先在 hcom 窗口实例里对话（见 [hcom-instances.md](hcom-instances.md)），本文档的命令行通道是它的落回；同模型子 Agent 只在两方都不可用时兜底。embedded-headless 模式只选一方，见 [§ embedded-headless 模式](#embedded-headless-模式dev-workflow-组审查)。

> **适用范围限定**：以下三级链仅适用于 adversarial-review skill 的 **multi-turn 模式**。embedded-headless 模式**只用指定的审查方、T1/T2 与 agy CLI，不执行 T3 分支**——T3 Task 子 Agent 是同进程独立上下文，不满足 dev-workflow "外部独立审查" 承诺。本文档"降级探测流程"和"T3"相关段落仅在 skill multi-turn 模式下生效。

> **设计说明**：T1 直接使用 codex CLI（非 companion 脚本），因为 `CLAUDE_PLUGIN_ROOT` 在 skill 上下文中不可用。
> adversarial-review skill 对外部审查输出做二次加工（解析、映射、AR-XXX 合成、收敛评分），是 skill 层面的有意架构选择；dev-workflow embedded-headless 模式下则由组审查调度自行生成摘要和状态，不经过本 skill 的二次加工层。

> **ACP（Agent Client Protocol）接入搁置，⛔ 未下结论**（2026-09-28 核对 agent-hub 后）：agent-hub 仅有设计文档、进度 0/20，没有可复用的实现；其实测（`docs/research/2026-09-06-agent-runtime-facts.md`）未消除下列任一顾虑。待用户实现 agent-hub 后再定。
> 已知事实：OpenCode 原生支持 `opencode acp`；codex / claude 需适配器，已迁入官方组织 `@agentclientprotocol/codex-acp`、`@agentclientprotocol/claude-agent-acp`（旧 `@zed-industries/*` 命名空间检索会误判不存在）；客户端可用 `acpx`（本机未装，其 claude 适配器 pin 落后）。
> 顾虑核对：① 丢 `--output-schema` —— **成立**，四家适配器均未声明结构化输出，截断判定只剩尾标记；② 失败分类表 —— **需重映射**，适配器报 JSON-RPC 错误码（如 `-32000 Authentication required`、fork 后未 resume 的 `-32603 Session not found`），额度类信号是否透出未实测；③ T1b 的 `CODEX_HOME` 透传 —— **未知**，agent-hub 自己也挂为待决项（ACP 下配置隔离归属未定）。潜在收益不变：换任意厂商当第三方，解决「宿主与审查者同为 codex 即自审」。

---

## 降级探测流程（skill multi-turn 模式专用）

> dev-workflow embedded-headless 模式不走本章 T3 分支，选择规则见 [§ embedded-headless 模式](#embedded-headless-模式dev-workflow-组审查)。
>
> ⚠️ **T1b 目前也不属于 embedded-headless 的共享契约**——本次只修 skill multi-turn 模式。
> dev-workflow 侧要获得同样的额度韧性需单独接入（消费方尚未接），⛔ 不要假设它已生效。

### 首选通道探测（首次调用时执行）

```
T1 检测 codex CLI（两步验证，含真实工具调用）→ 成功则 T1 为首选
  ↓ codex 不在 PATH / 未认证 / 冒烟调用失败
T2 尝试 codex-mcp 首次调用 → 成功则 T2 为首选
  ↓ 连接错误 / 工具不存在 / 超时
T3 使用 Task 子 Agent 为首选（无条件可用）
```

> ⛔ **交互调用（S2.5 会询问审查方式）时，探测只到 T2 为止**：T1、T2 都不可用即判「codex 不可用」，⛔ 不把 T3 锁成首选。T3 何时能用以 [cross-validation.md § 一方失败](cross-validation.md) 为准。上图最后一行只适用于无法提问、沿用改造前行为的调用。

> **T1b 不参与首选探测。** 它只在运行期被「额度/限流耗尽」这一类失败触发（见 [§ 失败分类](#失败分类完整判据表)），
> 因为它与 T1 是同一通道的不同计费后端，正常情况下没有理由用它。

### 每轮执行规则

- `primary_method` 只在首次探测时确定
- 每轮优先使用 `primary_method`；当轮失败则临时降级到下一级
- 单轮失败只影响本轮实际通道（`review_method`），下一轮默认仍先尝试 `primary_method`
- 连续 2 轮失败 → 永久降级，更新 `primary_method` 为下一级
- 报告记录 `primary_method`、`review_method`、`fallback_events`（如有）

---

## T1：codex CLI

### 检测（两步验证）

**Step 1** — 版本检查：

```bash
which codex && codex --version
```

**Step 2** — 冒烟调用（仅首次）：**必须含一次真实工具调用**。

```bash
SENTINEL="codex-smoke-$$"
SMOKE=$(mktemp); OUT=$(mktemp)
echo "$SENTINEL" > "$SMOKE"

codex exec --sandbox read-only --ephemeral --skip-git-repo-check \
  -o "$OUT" "读取文件 $SMOKE 并原样输出其内容，不要解释。"
RC=$?                                    # ⛔ 必须单独保存 codex 自己的退出码

if [ "$RC" -eq 0 ] && [ -s "$OUT" ] && grep -q "$SENTINEL" "$OUT"; then
  SMOKE_OK=1                             # 三条同时成立才算通过
else
  SMOKE_OK=0
fi
rm -f "$SMOKE" "$OUT"
```

**三条判据必须同时成立**：`codex` 退出码为 0 **且** 最终消息文件非空 **且** 内容含哨兵。

- 三条全真 → T1 可用，锁定为 `primary_method`
- 任一条不成立（非零退出、panic、无最终消息、超时、输出不含哨兵） → T1 不可用，尝试 T2

> ⛔ **不得写成 `codex exec ... | grep -q <哨兵>`。** 管道的退出码是 **`grep` 的**，
> codex 自身的非零退出会被完全吞掉——本地实证：`sh -c 'exit 7' | grep -q ""` 整体返回 1，
> 上游的 7 消失。且 `grep -q` 命中即关闭管道，可能给上游送 SIGPIPE。
> **这正是本次改动一度重犯的错误**：初版冒烟就是这个管道写法，而它要防的恰是同一类
> 「靠单一信号反推成功」的误判（见 [笔记 § 两处推断错误](../../../docs/audits/2026-09-01-adversarial-review-quota-resilience-notes.md)）。

> ⛔ **不得用纯问答做冒烟测试**（原实现是 `echo "Reply with exactly: OK" | codex exec`）。
> **实测存在「纯问答通、工具调用全败」的后端**：OpenRouter 后端在错误的模型 id 下纯问答正常返回，
> 工具调用则 100% 报 `tool exec invoked with incompatible payload`（见 § T1b 已知坑）。
> 审查必须读文件与 diff——**纯问答通过不能证明这个通道能做审查**。

> **非交互前提**：所有 `codex exec` 调用使用 `--sandbox read-only`（无危险操作，不触发审批）。
> 如果用户环境配置了交互审批策略，可能需要额外传递 `--full-auto` 或确保 profile 为非交互模式。
>
> ⛔ **brief 写在命令行参数里时必须关闭标准输入**：`codex exec … "<brief>" < /dev/null`。本仓实测漏关一次，进程挂起 18 分钟没开始工作。用标准输入传 brief 的路径（见下方 § 方案/设计/文档审查）读完自然收到结束信号，⛔ 不得给它加 `< /dev/null`。

### 代码审查（结构化输出）

```bash
SCHEMA_PATH="skills/adversarial-review/references/review-output.schema.json"
codex exec --sandbox read-only \
  --output-schema "$SCHEMA_PATH" \
  --ephemeral \
  -o /tmp/codex-review-output.txt \
  "<adversarial prompt + 用户关注点>"
```

- 使用 `codex exec`（非 `codex review`），因为只有 `exec` 支持 `--output-schema`
- `--output-schema` 指向 `skills/adversarial-review/references/review-output.schema.json`（从仓库根目录起算的完整相对路径），强制结构化 JSON 输出
- ⚠️ 路径依赖工作目录为仓库根。如果 skill 运行环境不同，需先解析为绝对路径
- `-o <tmpfile>` 将最终消息写入文件，避免 stdout banner/日志污染
- `--sandbox read-only` 确保只读；`--ephemeral` 不持久化会话
- codex 在 repo sandbox 内运行，可自行执行 `git diff` 读取变更
- 输出文件内容为结构化 JSON：`{ verdict, summary, findings: [...], next_steps }`

### Adversarial Prompt 模板

按审查对象类型拆分两版，共享 adversarial 指示。

**workspace diff 版**（默认，用于 `git diff` 审查）：

```
Adversarial software review. Break confidence in the uncommitted changes, don't validate them.
Run `git diff` and `git diff --staged` to collect the changes, then review them.

<共通 adversarial 指示>

User focus: <用户关注点>
```

**explicit file/content 版**（用于指定代码文件的场景）：

```
Adversarial software review. Break confidence in the provided code, don't validate it.
Review the file(s) specified below directly; do not run git diff.

<共通 adversarial 指示>

Files to review: <文件路径>
User focus: <用户关注点>
```

**共通 adversarial 指示**：

```
Operating stance: Default to skepticism. Assume the change can fail in subtle,
high-cost, or user-visible ways until the evidence says otherwise.

Attack surface priorities:
- auth, permissions, tenant isolation
- data loss, corruption, irreversible state changes
- rollback safety, retries, partial failure, idempotency gaps
- race conditions, ordering, stale state, re-entrancy
- empty-state, null, timeout, degraded dependency behavior
- version skew, schema drift, migration hazards
- observability gaps

Report only material findings. Every finding must include affected file,
line range, confidence score (0-1), and concrete recommendation.
Use needs-attention if any material risk found; approve only if no substantive finding.
```

### 方案/设计/文档审查（stdin 输入）

```bash
# 方式 1：here-doc（推荐，避免 shell 展开）
cat <<'EOF' | codex exec --sandbox read-only --ephemeral -o /tmp/codex-review-output.txt -
<S2 审查 brief 内容>
EOF

```

- 长 brief 通过 **stdin** 传入（`-` 表示从 stdin 读取 prompt），避免 shell quoting 和长度限制
- ⚠️ 使用 `cat <<'EOF'`（单引号 EOF 禁止 shell 展开），不要用 `echo "..."` 双引号包裹长文本
- 短 brief（< 500 字符且不含特殊字符）可直接作为 argv 参数
- brief 中已要求 AR-XXX/P1-P3 格式输出
- 无 `--output-schema` 约束，输出为自由文本

#### ⛔ brief 末尾必须强制尾标记（截断检测的唯一判据）

文本审查没有 schema 可校验，**尾标记是判断「输出完整」的唯一机械手段**。brief 结尾必须包含：

```text
## 输出收尾（强制）

⛔ 无论结论如何，你的输出**必须**以下面这一行结束，前后不加任何字符：

=== END OF REVIEW ===

如果你因任何原因无法完成审查，也必须先说明原因再输出该行。
```

消费侧判定：

| 输出状态 | 判定 |
|---|---|
| **`rstrip()` 后最后一行等于** `=== END OF REVIEW ===` | 完整，正常解析 |
| 有内容但**无该标记** | **截断** → 标 `truncated: true`，⛔ 不得解析为 findings、⛔ 不得判 PASS |
| 有标记，但标记**之后**还有非空内容 | 同样判异常（标记必须在末尾） |
| 无内容 | 按「通道不可用 / 超时」处理 |

⛔ **不得用字节级 `endswith(marker)` 判定**：模型与 CLI 的输出**通常带末尾换行**，字节级比对会把
正常完成的审查判成截断 → 白重跑一轮。必须先 `rstrip()` 再比对最后一行。

> **为什么必须这样做**：额度可能在审查**进行中**耗尽——审查者已读完全部输入、正要输出结论时被切断，
> 产物有分析、有文件引用、有行号，**唯独没有裁决**。它是唯一「看起来像审查成功」的失败形态
> （实测发生过：读完整个 diff 后在裁决前断掉）。⛔ 不设此判据就必然把它当成「审过了、没发现问题」。

### 输出解析

**代码审查**（有 schema 约束 + `-o` 文件输出）：

1. 读取 `-o` 指定的 tmpfile（纯最终消息，无 banner/日志）
2. `JSON.parse` 取 `{ verdict, summary, findings, next_steps }` 顶层字段
3. 映射 severity → P1/P2/P3，分配 AR-XXX ID

**严重程度映射**：

| codex severity | 技能 severity |
|---------------|--------------|
| critical      | P1           |
| high          | P1           |
| medium        | P2           |
| low           | P3           |

**AR-XXX ID 合成**：按 `findings` 数组顺序分配 AR-001、AR-002…
字段映射：title→description, body→details, file:line_start-line_end→location, recommendation→suggestion

**方案/文档审查**（无 schema）：与 T3 相同的文本解析路径。

**容错策略**：

- 代码审查 JSON 校验优先级（⛔ 不可颠倒）：只有完整通过 schema 校验才算审查结果；校验失败时分流：**不完整 / 缺 `verdict` = 截断，⛔ 不得回落文本解析或 AR-001**；只有「JSON 完整但格式异常」才走文本解析，文本也不可解析才包装为单条 AR-001（P2）交 S5 人工验证
- stderr 噪音处理：仅取 `-o` 文件或 stdout，忽略 stderr（可能含 telemetry/progress 信息）

### 审查循环（rework）

- 代码审查：直接重新运行 `codex exec --output-schema <schema-path> ...`（codex 在 sandbox 内重新读取最新 diff）
- 方案/文档审查：重新运行 `codex exec`，通过 stdin 传入修复后内容 + 上轮上下文

---

## 失败分类（完整判据表）

⛔ **不得一律按"失败"降级**——失败类决定路由。⛔ 截断（代码审查 JSON 不完整或缺 `verdict`、文本缺尾标记）不是审查结果：不得当发现列表消费、不得判 PASS、不得写入 `findings`，标 `truncated: true`。

| 失败类 | 识别信号 | 路由 | 计入「连续 2 轮永久降级」？ |
|---|---|---|---|
| **额度 / 限流耗尽** | `usage limit` / `rate limit` / `quota` / `try again at <时间>` | → **T1b**（⛔ 不降 T2，共用订阅）| ⛔ **不计入**（时间窗口问题，非通道问题）|
| **中途截断（伴额度信号）** | 有输出但无裁决，**且**输出含 `usage limit` / `try again at` 等 | 同额度类 → T1b | ⛔ 不计入 |
| **输出契约失败（无额度信号）** | 有输出但无裁决，**且无任何额度信号** | 原通道**重跑一次**；再次缺失 → 判**输出契约失败**，可换通道或报告用户，⛔ **不得伪装成额度类** | ⛔ 不计入 |
| 工具协议不兼容 | `incompatible payload` + 重连耗尽 | 该后端标**不可用并跳过** | 计入 |
| 通道不可用 | `which codex` 失败 / MCP 连接关闭 / 命令不存在 | → 下一级 | 计入 |
| 超时 | 无输出且超时 | → 下一级 | 计入 |
| 输出格式异常（非截断）| JSON 完整但字段类型错 / 文本不可解析 | 不降级，按 § 输出解析的容错策略处理 | 不计入 |

**为什么额度类不计入永久降级**：额度会自行恢复。一次限流若触发永久降级，会把后续**全部**审查钉死在更弱的通道上——单次故障造成长期能力损失。

**为什么工具协议不兼容要「跳过」而非「重试」**：实测该错误下 codex 自动重连 5 次全部失败。它是配置层不匹配，重试不会改变结果，只消耗时间。

### 额度耗尽的默认行为：报告并停下

T1 额度耗尽且 T1b 不可用时（双方模式下还须 agy 也未成功，见 [cross-validation.md § 一方失败](cross-validation.md)），⛔ 不自动降级到 T3，不自行决定"就这样吧"。必须报三项由用户决定：**已耗尽的通道** / **重置时间**（原文照抄，如 `try again at 7:48 PM`）/ 可选项（等待 · 降 T3 附折损说明 · 换后端）。降 T3 是真实的检出率损失，不应静默发生。

---

## T1b：codex CLI · 备用计费后端

### 用途与边界

| | |
|---|---|
| 何时用 | **仅**「额度/限流耗尽」类失败触发（见 [§ 失败分类](#失败分类完整判据表)）|
| 为什么排在 T2 前 | 同一 CLI、同一模型档次，**只换计费后端 → 审查质量不降级**。而 T2（codex-mcp）与 T1 共用同一订阅额度，额度耗尽时降 T2 必然同样失败，纯属白跑一轮 |
| ⛔ 不参与首选探测 | 它不是独立能力层，只是 T1 的另一个计费出口 |

### 选取规则

⛔ **`model_provider` 不是计费身份**，不得用它判断「是否独立额度」：同一 provider 可对应不同账号 / 项目 / key；不同 provider id 也可能共用同一 key 或预算池。

**候选必须显式声明，⛔ 不靠推断**。约定在主 `CODEX_HOME` 下的独立文件 `adversarial-review.toml` 写有序候选表（主 home 默认 `~/.codex`）。

> ⛔ **不要写进 `config.toml`**：codex 按官方 schema 解析 `config.toml`，自定义表会在启动时报 `unrecognized setting` 并被忽略；独立文件 codex 不读，由本 skill 自行读取。

> ⚠️ **没有这张表 = T1b 不可用**（走下方流程第 1 步的「不存在」分支）。
> 装好 skill 但没建表时，额度耗尽仍然只能报告并停下——**声明了 T1b ≠ T1b 通了**。
> 首次使用前请按下方格式建表，并跑一次 § T1 Step 2 的冒烟（含真实工具调用）确认。

```toml
# $CODEX_HOME/adversarial-review.toml
# 主通道自己的计费身份 —— ⛔ 必填，否则第 3 步无可比较的左值
billing_group = "openai-subscription"

# [[alt_backends]] —— 供本 skill T1b 使用的有序候选
# 本表由人维护：谁跟谁共用额度只有你知道，⛔ 不可从 model_provider 推断
[[alt_backends]]
codex_home    = "~/.codex-openrouter"
billing_group = "openrouter-personal"   # 与主 home 的 billing_group 不同 = 独立额度
quality_tier  = "peer"                  # peer=同档可用于正式审查 / lower=仅应急
auto_use      = true                    # false = 仅在用户明示时使用
```

> ⛔ **主通道的 `billing_group` 必填。** 缺它时「跳过同计费组的候选」这条规则**没有左值可比**——
> 会把同一额度池的后端误当独立额度，冒烟通过、正式审查再次撞额度，白跑一整轮。
> **缺失时 fail-closed：T1b 判不可用，⛔ 不自动使用。**

流程：

1. 读候选表 `adversarial-review.toml`（不存在、或主通道缺 `billing_group` → T1b 不可用，按 [§ 额度耗尽的默认行为](#额度耗尽的默认行为报告并停下) 处理）
   - 旧约定兼容：该文件不存在但 `config.toml` 仍有 `[adversarial_review]` / `[[adversarial_review.alt_backends]]` 时，按同样语义读旧表继续本轮，并在报告中提示用户把它挪到 `adversarial-review.toml`（去掉 `adversarial_review` 前缀）
2. **路径归一**：把每个 `codex_home` 解析为**绝对路径**（展开 `~` 与环境变量）。⛔ 从 TOML 读出的是字面字符串，`~` **不会自行展开**——直接赋给 `CODEX_HOME` 会得到 `path does not exist`，且该报错长得像「没配好」而非「没展开」，极易查错方向。解析失败或目录不存在 → 该候选不可用
3. 跳过：`billing_group` **与主通道相同**的、`billing_group` 与本轮已耗尽通道相同的、`auto_use = false` 的，以及**本轮已试过的**（见第 6 步）
4. 按表中顺序（⛔ 不按字典序）逐个跑 § T1 Step 2 冒烟（**含真实工具调用 + 三条判据**）
5. 第一个通过且 `quality_tier = "peer"` 的即为 T1b；只有 `lower` 档通过 → 视同 T1b 不可用，报告时把它列为「可选降级项」交用户决定
6. **T1b 本身也额度耗尽** → ⛔ **不得再路由回 T1b**：把该候选的 `codex_home` **绝对路径**加入本轮「已试集合」（⛔ 按 `codex_home` 去重，不按 `billing_group`——同组可能有多个可用 home），回到第 3 步取下一个；候选耗尽 → 报告并停下
7. 全部不通过 → T1b 不可用

> **「已试集合」的生存期是本次审查会话**，⛔ 不跨会话持久化——额度会自行恢复，持久化会让下次审查错过已恢复的候选。

⛔ 候选表中 **不得出现任何凭证**（key / token）；凭证仍由各 `CODEX_HOME` 自己的 auth 块提供。

> ⚠️ **`quality_tier` 是人工断言，不是冒烟能验证的属性。** 冒烟只证明「该后端能调工具并返回」，
> ⛔ **不证明模型质量与主通道同档**。`peer` 的可信度完全来自维护者，把弱模型标成 `peer` 会让
> 审查质量静默下降且无人察觉。⛔ 不要把「通过冒烟 + 标了 peer」当成系统验证出的质量结论。

调用与 T1 完全一致，只多一个环境变量（**用第 2 步归一后的绝对路径**）：

```bash
CODEX_HOME=<绝对路径> codex exec --sandbox read-only --output-schema <schema> -o <tmpfile> "<prompt>"
```

### ⚠️ 已知坑：OpenRouter 后端的模型 id 决定工具调用能否工作

**症状**：纯问答正常，**任何需要工具的调用 100% 失败**，报 `codex_core::tools::router: Fatal error: tool exec invoked with incompatible payload`，重连 5/5 后放弃。

**机制**（本地矩阵强支持，⛔ 但未用原始请求/响应或源码最终确认）：

> codex 的**本地模型元数据查找结果**决定它注册哪套 `exec` 工具表示。认得的模型 → 该家族原生表示（OpenRouter 的兼容层无法完整往返）；认不出 → 通用 fallback 表示（可往返）。

**决定性证据**——`~openai/gpt-latest` 的 `alias_target` 就是那个直接点名会失败的模型：

```jsonc
// GET https://openrouter.ai/api/v1/model/~openai/gpt-latest
{ "id": "~openai/gpt-latest",
  "alias_target": { "slug": "openai/gpt-5.6-sol" } }   // ← 同一底层模型
```

**同一模型、同一 provider、同一端点，只有 id 字符串不同**，一个通一个全败。所以差异 100% 在 codex 侧的元数据查找，**不在 OpenRouter 对该模型的处理上**（其 `/models` 也显示全部 `gpt-5.6-*` 变体均声明支持 `tools`）。

| 模型 id | codex 元数据 | 工具调用 |
|---|---|---|
| `gpt-5.6-sol` / `openai/gpt-5.6-sol` / `-terra` / `-luna` | ✅ 认得 | ❌ 全败 |
| `~openai/gpt-latest`（**官方 cookbook 值**，解析到 `-sol`）| ❌ `metadata not found → fallback` | ✅ 通 |

⚠️ **相关上游 issue 是线索不是定论**：[#18330](https://github.com/openai/codex/issues/18330) 记录了「不受支持的 tool 类型」，但「CLI 直接转发 / IDE 会过滤」是报告者的 *Analysis suggests*，无维护者确认或修复提交；`Closed as not planned` 也 ⛔ 不等于「永远不会修」。[#37825](https://github.com/openai/codex/issues/37825) 请求为 `exec` 增加 function-backed transport，说明该能力尚未稳定提供。

⛔ **备用 home 的 `config.toml` 必须用 codex 无法解析元数据的 id**（`~` 是 OpenRouter 的别名路由前缀，正好满足）。
参见 [OpenRouter 官方配置](https://openrouter.ai/docs/cookbook/coding-agents/codex-cli)。

> **这个坑正是「冒烟测试必须含真实工具调用」的来源**：错配 id 下纯问答完全正常，
> 只有真调工具才暴露。用纯问答冒烟会把一个做不了审查的后端判为可用。

---

## T2：codex-mcp

### 工具选择

| 审查类型 | 使用工具 | 说明 |
|----------|---------|------|
| 代码审查（**未提交**改动） | `mcp__codex-mcp__review-code` | 传入 prompt（审查 brief）+ `uncommitted: true` |
| 代码审查（**已提交**改动） | `mcp__codex-mcp__review-code` | 传入 prompt（审查 brief）+ **显式 diff 内容或 commit 范围**，⛔ 不得传 `uncommitted: true` |
| 方案 / 设计 / 文档审查 | `mcp__codex-mcp__delegate-task` | 传入 goal（审查 brief）+ mode: "plan" |

> **为什么区分两行**：`uncommitted: true` 在改动已落盘时会得到**空 diff**——审查照常返回"无问题"，但它什么都没看到。本 skill 独立调用时默认审工作区（未提交），故用第一行；`dev-workflow` 组审查在提交后进行，必须用第二行，材料取自 `keel task diff`（见 [verification-flow.md § 组审查](../../dev-workflow/references/verification-flow.md#组审查)）。

### allowedPaths 问题

`delegate-task` 的 `allowedPaths` 为必填且不能为空，即使 `mode: "plan"` 也是如此。
**解决方案**：传 `allowedPaths: ["."]` + `mode: "plan"`。`allowedPaths` 仅为满足工具参数约束的最小路径范围，只读保证由 `mode: "plan"` 和调用方工作流提供。

### 工作流程

```
1. 发起审查
   ├── 代码 → review-code（传入 diff + 审查 brief）
   └── 方案/文档 → delegate-task（传入审查 brief + mode: "plan" + allowedPaths: ["."]）

2. 等待完成
   └── check-task 轮询，直到状态为 completed / failed

3. 获取结果 → 返回 S4 展示

4. （如需补充信息）
   └── reply-task 提供额外上下文

5. （审查循环中，需要重新审查）
   └── rework-task 传入修复后的新版本 + 上一轮审查上下文

6. （审查通过，达成共识）
   └── accept-task 关闭任务

7. （调用失败，非降级场景）
   └── retry-task（最多重试 2 次）
```

### 审查 Brief 构建要点

传给 codex-mcp 的审查请求应包含：
- 变更的**原因**（WHY）——不只是 diff，还要说明为什么做这些修改
- 完整的**审查对象**——diff 或文件内容
- 明确的**审查维度**——见 [SKILL.md](../SKILL.md) 审查请求模板
- **输出格式要求**——结构化发现列表（id/severity/description/location/suggestion）

---

## T3：Task 子 Agent

### 触发条件

所选的外部审查方全部未成功，且用户同意降级时使用，判据见 [cross-validation.md § 一方失败](cross-validation.md)。无法提问的调用沿用改造前行为：T1 和 T2 均失败时使用。

### 子 Agent 审查员 Prompt

通过 Task 工具启动子 Agent 时，使用以下 prompt 模板：

```
你是一位独立的对抗性代码/方案审查员。你的职责是从独立视角审查提供的内容，找出真正的问题。

## 审查对象（含审查维度）

<插入审查 brief>

## 输出要求

对每条发现，严格按以下格式输出：

- **id**：AR-001, AR-002...（顺序编号）
- **severity**：P1（阻塞正确性）/ P2（应修复）/ P3（建议改进）
- **description**：问题的具体描述
- **location**：具体位置（文件:行号，或文档中的段落引用）
- **suggestion**：修复建议

如果没有发现问题，明确说明"未发现问题"并简要说明审查覆盖范围。

## 注意事项

- 聚焦真正的问题，避免吹毛求疵
- P1 仅用于阻塞正确性的问题，不要滥用
- 每条发现必须有具体的位置引用，不接受泛泛而谈
```

### 工具映射表

| codex-mcp 工具 | Task 子 Agent 等价操作 |
|---------------|---------------------|
| `delegate-task` / `review-code` | 启动新 Task，传入审查员 prompt + 审查 brief |
| `check-task` | Task 工具同步返回，无需轮询 |
| `reply-task` | 启动新 Task，包含原始审查 + 补充信息 |
| `rework-task` | 启动新 Task，包含修复后内容 + 上一轮审查上下文 |
| `accept-task` | 无需操作，直接继续 |
| `retry-task` | 重新启动 Task（同样的 prompt） |

---

## agy CLI（第二个外部审查方）

> 2026-11 本机 `agy` 1.5.7 实测。skill multi-turn 模式与 embedded-headless 模式都可用；没有备用通道，失败即该方失败（处置见 [cross-validation.md § 一方失败](cross-validation.md)）。

### 模型选取

`agy models` 列出 `<id>\t<显示名>`。⛔ 不得选与宿主 Agent 同族或与 codex 同族的模型——那会让交叉验证退化成自审。embedded-headless 模式只选一方，这里改为排除与写代码的模型同族的，不排除宿主和 codex 的族。默认取剩余模型里的最高档；用户口头指定时以用户为准。

### 检测

`which agy`，再做一次**含真实工具调用**的冒烟（理由同 T1）：

```bash
SENTINEL="agy-smoke-$$"; SMOKE=$(mktemp); OUT=$(mktemp)
echo "$SENTINEL" > "$SMOKE"
agy -p "读取文件 $SMOKE 并原样输出其内容，不要解释。" --mode plan --sandbox \
    --add-dir "$(dirname "$SMOKE")" --model <模型 id> --print-timeout 120s < /dev/null > "$OUT"
RC=$?
```

判据与 T1 相同，三条同时成立才算可用：退出码 0 **且** 输出非空 **且** 输出含哨兵。⛔ 不得只看退出码——实测 agy 在工具被拒时**退出码仍是 0、输出为空**。

### 调用

```bash
# 文本类（方案/文档审查、独立方案、独立调研）——brief 末尾同样强制尾标记
agy -p "<brief>" --mode plan --sandbox --model <id> --print-timeout 600s < /dev/null

# 代码审查（结构化）
agy -p "<brief>" --mode plan --sandbox --model <id> --print-timeout 600s \
    --output-format json --json-schema "$SCHEMA_ABS" < /dev/null   # SCHEMA_ABS = 本 skill 目录下 references/review-output.schema.json 的绝对路径
```

- ⛔ `--print-timeout` 必须带单位（`600s` / `10m`），纯数字会被拒绝并打印用法（退出码 2）。
- ⛔ 必须 `< /dev/null`：brief 走命令行参数，标准输入不关会一直等。
- `--mode plan --sandbox` 下不写工作区（实测后 `git status` 干净）。
- ⛔ **agy 在命令行方式下不能执行命令**（窗口实例里可以，见 [hcom-instances.md](hcom-instances.md)）（`git diff` / `git show` 都会被拒，见下方失败信号）。brief 与 diff 先写成临时文件，命令行只说「读取 <路径> 并按其中要求执行」，并用 `--add-dir <临时目录>` 放行该目录；仓库内的文件它可以直接读。
- 结构化代码审查的 schema 与 T1 是同一个文件（`skills/adversarial-review/references/review-output.schema.json`），先解析成**绝对路径**再传；提示词用 § Adversarial Prompt 模板，与 codex 一致。
- 联网能力未实测。需要联网的独立调研，agy 一侧先按「只能读本地文件」对待，并在结论里写明。

### 解析

**先判失败，再判截断**：退出码非 0，或输出为空 → 按下方失败信号归类为失败，⛔ 不按截断重跑。输出非空时才往下解析。

结构化输出是一个外层 JSON，审查结果在它的 `response` 字段里，且该字段在 JSON 之前**带有过程叙述文字**。取 `response` 中**最后一个完整的顶层 JSON 对象**，再按 schema 校验；取不到或缺 `verdict` → 判截断，其余分流同 § 输出解析的容错策略。严重程度映射与 AR-XXX 合成沿用上方 § 输出解析。文本类输出的截断判定同样看尾标记。

### 失败信号

| 失败类 | 识别信号 | 是否实测 |
|---|---|---|
| 模型不可用 | 退出码 1，stderr `invalid model selection … is not recognized as a known model` | ✅ |
| 参数错误 | 退出码 2，stderr 打印用法 | ✅ |
| 工具权限被拒 | **退出码 0、输出为空**，stderr `no output produced — a tool required the "command" permission` | ✅（brief 让它跑 `git show` 时出现）|
| 超时 | 超过 `--print-timeout` 无完整输出 | 未实测 |
| 额度 / 限流、鉴权失效 | 信号文本未知 | 未实测——遇到时原文照抄进结论，并补进本表 |

失败后的处置不在本表，见 [cross-validation.md § 一方失败](cross-validation.md)。

---

## embedded-headless 模式（dev-workflow 组审查）

dev-workflow 的组审查（[verification-flow.md § 组审查](../../dev-workflow/references/verification-flow.md#组审查)）复用本文档的调用契约，但不调用整个 skill：skill 的 multi-turn 流程要 AskUserQuestion，作为子流程运行时会阻塞。用户仍可独立调用 `/adversarial-review` 做交互式审查。dev-flow 的集中审查同样按本节选外审方并沿用调度契约第 1–3 条：依据为各项执行契约，材料为 dev-flow 生成的补丁文件（替代第 1 条的材料路径），结论写进其交付报告（不写第 4 条的 L2 与台账）。

### 选外审方（本规则只写在这里）

先看条件，四条都要满足：

- **实际模型族**与写本组代码的模型都不同。按实际写代码的模型判，不按宿主判：代码可能派给了别的模型写。
- 没参与本组实现。
- 能读到材料和依据。
- 按同一份 brief 交回结论和依据，足够组织审查的会话判定结果。

写代码的模型，派活方知道就直接用，不知道看[交卡消息](../../dev-workflow/references/executor-mode.md#交卡消息字段)；两边都没有就停在这一步问用户，⛔ 不猜。codex 的模型族按其实际配置的模型判定，agy 按 [§ agy CLI 模型选取](#模型选取)选。

- 按顺序取第一个符合条件的：用户或派活方指定的审查方 → codex（T1 → T2）→ agy CLI。后两者的可用性按各自的冒烟检测（[T1 检测](#检测两步验证)、[agy 检测](#检测)）。
- 都没有 → `EXT_BLOCKED`，停下交用户。⛔ 不退回同模型审查，⛔ 不用 T3。

### 调度契约

1. **brief**：组的依据（F 的 AC、02 设计、03 用例；无 F 组为关联约束；轻量入口为简短契约）+ 材料文件路径（`docs/devdocs/audit/<组>/review.diff`）+ 先看全局（结构、跨卡一致性、是否达成 F 目标）再看细节的要求。⛔ 不放 verify 的结论，避免污染外审视角。走文本通道（T2 `review-code`）时 brief 末尾带尾标记（§ T1 方案/设计/文档审查）；结构化通道（codex T1、agy 代码审查）不加，截断按各自的 § 输出解析 / § 解析判定。
2. **调用**：指定的审查方用它自己的方式送同一份 brief；codex T1 用 § 代码审查（结构化输出），读材料文件；T2 用 `review-code` 传显式 diff 内容；agy 用 § agy CLI 代码审查，`--add-dir` 放行材料所在目录。
3. **一次组审查只外审一轮**。有 blocker 时由 dev-workflow 开修复卡，复审是新的一轮；第二轮仍有 blocker 由 dev-workflow 停下交用户，调度方 ⛔ 不自动循环。
4. **产出**：组织审查的会话写 L2 到 `docs/devdocs/audit/<组>/external-review.yaml`；组内各卡的 `ext_review_state` 由 L2 派生后经 `.keel/bin/keel task set <id> --ext-review-state <值>` 写入。原始输出可选落 `docs/devdocs/audit/<组>/external-review-raw/round-<N>.txt`，不参与判定。

### 状态判定真值表

值域与放行语义见 [constraints.md § 独立审查状态机枚举](../../shared/constraints.md#独立审查状态机枚举canonical-值域跨-skill-协议)。按优先级从高到低，命中即返回：

| 优先级 | 输入 | → `ext_review_state` | 恢复 |
|---|---|---|---|
| 1 | 没有可用的异种外审方 | `EXT_BLOCKED` | 用户装好 / 修好外审方后重审，或决定该组怎么处理 |
| 2 | 审查方交回的内容缺结论或依据；或 L2 yaml 缺失、不可解析、缺必需键 | `EXT_UNRESOLVED` | 重跑或换另一异种外审方；⛔ 无可复核证据不放行 |
| 3 | `status=success` ∧ `blockers=[]` | `EXT_REVIEWED` | —（唯一放行） |
| 4 | 其余（未通过、调用失败、截断） | `EXT_UNRESOLVED` | 有 blocker → 开修复卡复审；调用失败 → 重跑或换另一异种外审方 |

### L2 证据（唯一权威）

```yaml
ext_review_state: EXT_REVIEWED | EXT_UNRESOLVED | EXT_BLOCKED   # 必需
status: success | failed | partial | interrupted                # 必需
blockers: []                                                    # 必需（数组，可空）
round: N                                                        # 必需（第几轮，≥ 1）
reviewer: codex-T1 | codex-T2 | agy | <指定审查方的名称> | none    # 必需；EXT_BLOCKED 时为 none
reviewer_model: <实际模型 id> | null                             # 必需，用于核对异族；EXT_BLOCKED 时为 null
author_models: [<写本组代码的模型 id>]                            # 必需，列全
attempts: [{channel: <通道>, reason: <不可用或同族的原因>}]        # EXT_BLOCKED 时必需，列出试过的每个通道
findings: []                                                    # 可选
```

缺任一必需键 → L2 无效（真值表第 2 行）。台账字段由 L2 派生，不单独校验。
