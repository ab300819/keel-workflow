# Realign 共享契约（规范升级回扫）

> 用户可要求整仓回扫，或按功能（pipeline 功能流程）或缺陷（bugfix）编号定向对齐。

## 目录

- 定位
- 回扫范围
- 编排层职责
- A/B 类 skill 的 realign 子流程骨架
- spec_version 规则
- 向后兼容（无元数据的旧产物）
- Dry-run 样例（首次调用 vs 二次调用）
- realign-log 格式
- 安全不变量（realign 必须遵守）
- 一次性升级提示（阶段 3）
- 与 retrofit 的边界
- 与 codebase-insight 的关系

## 定位

**realign = policy re-evaluation**：keel 规范升级后，让已完成的产物/任务按新规范"查漏补缺"。与 `dev-workflow` 的"中断续做（execution resume）"**语义不同**，不可混用。

| 维度 | 续做（resume）| realign |
|---|---|---|
| 触发 | 流程中断未闭环 | 规范升级后想对齐 |
| 输入 | 任务未完成 | 任务已完成但按旧规范 |
| 输出 | 恢复执行到完成 | 追加差距补齐 + realign-log |
| 证据 | 首次生成完整证据 | 保留原证据，**不作废** |

## 回扫范围

默认检查整仓规范差距（`spec`），可限定路径、功能或缺陷。只预览时只跑下面的 drift 报告并按各 skill 的 Matrix 列差距，不写业务产物、不记决策、不执行迁移或补齐。要求执行时按下文确认并补齐。文档健康回扫（`health`）另见[健康回扫](realign-scope-health.md)。

## 编排层职责

1. **扫描**：跑 `python3 <pipeline_dir>/scripts/health-lint.py --report drift --target <项目根>`（只读，判定规则与输出见 [health-lint-implementation.md § 查询模式](health-lint-implementation.md#查询模式)）；`legacy` 的产物归 retrofit（见「与 retrofit 的边界」）；`ahead`（产物比本机插件新）遇到即停，提示先升级插件。
2. **分组**：按 A 类（keel 主链路产物）与 B 类（requirements 的洞察日志 / backlog / retrofit）分别分组差距项，总览报告两段呈现。
3. **调度**：按下列顺序处理。握手 `task` 写明阶段、回扫对象与范围，需求写「回扫需求」，设计写「设计，回扫设计」，用例写「用例设计，回扫用例」，任务写「拆任务，回扫任务」。
   ```
   Phase 1（A 类 keel 主链路）:
     requirements → system-design（设计）→ verify（用例设计）→ system-design（拆任务）→ dev-workflow
   Phase 2（B 类旁路，若文件存在）:
     requirements（洞察日志 `05-insights.md`）→ backlog（仅当 docs/devdocs/backlog.md 存在）→ retrofit（仅当 docs/devdocs/00-baseline.md 存在，见「与 retrofit 的边界」）
   ```
   开发按[开发回扫](../../dev-workflow/references/realign.md)委托 dev-workflow，握手 task 写「回扫开发，全部已完成任务」，定向时写「回扫开发 T-03」。旁路按各 skill 现有回扫接口调用。每阶段补齐结果交给下一阶段。B 类为可选（根据文件存在性判断是否调用）。
4. **汇总**：yaml-summary-v1 信封汇总各子 skill 的 `summary.details`，向用户呈现"N 个产物、M 个任务、K 处差距补齐"。
5. **幂等**：二次运行无新差距即 no-op。

### 台账迁移

扫描时发现 `04-dev-tasks*.md` 为 `tasks.v2`，或 `backlog.md` / `backlog/*.md` 为 `backlog.v2`，且没有 `docs/devdocs/state/meta.json`：先做本节，再进 Phase 1~2。未迁移项目的所有写状态命令都会拒绝执行。

1. 执行 `.keel/bin/keel migrate --dry-run`，把 `.keel/migration-report.md` 呈给用户：迁了什么、没认出什么、搬了哪些长文本。
2. restructuring 级，按 `confirm/restructuring` 逐项确认：
   - 无法映射的状态值，由用户指定后加 `--map-status "<原值>=<目标值>"`（可多次），⛔ 不猜。
   - 有未认出的任务时 `--apply` 会拒绝；用户同意让它们原样留在生成区外，才加 `--allow-partial`。
3. 按 [ledger/state-writers](../../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义) 执行 `.keel/bin/keel migrate --apply`（带上确认过的参数），无权时交回派你的会话，迁移完成前不继续。要求 `docs/devdocs` 没有未提交改动；回滚命令写在报告的「回滚」节。
4. 完成后询问用户是否安装 git 钩子：`.keel/bin/keel git-hook install`（同时装 pre-commit 与 commit-msg，已有 hook 时串接，不覆盖；行为见 [constraints.md § keel 工具](../../shared/constraints.md#keel-工具)）。

垫片缺失与非 0 退出码见 [constraints.md § keel 工具](../../shared/constraints.md#keel-工具)。

## A/B 类 skill 的 realign 子流程骨架

所有支持 realign 的 skill 按同一骨架运行（由各 skill 的 `references/realign.md` 实例化）：

```
1. 从 drift 报告拿到本 skill 产物的差距清单（`drift` 才回扫；`legacy` 归 retrofit）
2. 加载本 skill 的 Migration Matrix（各 skill references/realign.md）
3. 按 skill 自身的 diff matrix（references/realign.md 维护）定位差距
4. 输出差距清单，分两级：
     - additive     → 规范新增的必填章节/字段，可直接补齐追加
     - restructuring → 产物结构不兼容，必须 AskUserQuestion 用户逐项确认
5. 执行补齐：
     - additive 项：直接 Edit 补齐
     - restructuring 项：呈现 before/after 草案 → 用户确认 → Edit
6. 在产物尾部追加 realign-log 小节（见下方格式）
7. 幂等保证：二次运行无新差距即 no-op（log 只记新增差距）
```

## spec_version 规则

- **粒度**：按产物模板版本（与 skill 语义版本解耦）。示例命名：`design.v2`、`req.v1`、`tasks.v1`、`test.v1`。
- **bump 白名单**（触发 spec_version bump）：
  - ✅ 产物必填章节/字段/结构变化
  - ✅ 校验规则白名单变化（如 SOLID 硬约束从 4 条变 6 条）
  - ❌ 纯流程细化（如文案措辞、交互步骤顺序）
  - ❌ 参考文档链接更新
- **常量位置**：每个 A/B 类 skill 的 `references/realign.md` 顶部"当前 spec_version"小节记录当前常量值（职责单一源）。SKILL.md 顶部**不**重复该信息，仅通过"详细参考"指针链接到 realign.md。
- **差异矩阵**：每个 A/B 类 skill 的 `references/realign.md` 维护 `v1→v2→v3` migration items。
- **bump 触发**：skill 作者在修改产物必填章节/字段/结构时，同步更新 `references/realign.md` 顶部常量 + 填写 Migration Matrix 的对应条目。未同步 = spec 漂移。

## 向后兼容（无元数据的旧产物）

- 产物无 `spec_version` 字段 → 视为 `spec_version: legacy` → 归 `retrofit` 处理（大规模迁移，迁移末步补齐元数据），不由 realign 直接重写。
- 诊断入口：`health-lint --report drift`，规则见 [health-lint-implementation.md § 查询模式](health-lint-implementation.md#查询模式)。

## Dry-run 样例（首次调用 vs 二次调用）

> **说明**：以下为**示意**样例，用于展示报告格式与幂等性，非实际运行结果。样例里的版本号只为演示格式；各 skill 当前的 `spec_version` 常量与迁移矩阵以各自 `references/realign.md` 为准，⛔ 本文不复述。

**假想场景**：仓库有 3 个产物，其中 `02-system-design.md` 是 `design.v1`（假设常量已升至 `design.v2`），`04-dev-tasks.md` 是 `tasks.v1`（当前常量 `tasks.v1`，无 drift），`05-insights.md` 缺 frontmatter（legacy）。

### 首次预览

```
# Realign Dry-Run Report

扫描：3 个产物（A 类 2 / B 类 1）

## 差距总览

| 产物 | spec_version | 状态 | additive | restructuring |
|---|---|---|---|---|
| docs/devdocs/02-system-design.md | design.v1 → design.v2 | drift | 2 | 0 |
| docs/devdocs/04-dev-tasks.md | tasks.v1 | current | 0 | 0 |
| docs/devdocs/05-insights.md | (无 frontmatter) | legacy | — | — |

## 建议动作

- system-design（设计，回扫设计）  # 补齐 2 项 additive（「设计审查」节"原则校验"列、ADR"升级原因"条目）
- /retrofit  # legacy 产物（无 spec_version）归 retrofit 处理，见下方「与 retrofit 的边界」
- （04-dev-tasks.md 无需动作）

未执行任何修改（dry-run）。可要求 pipeline 执行规范回扫。
```

### 二次调用（realign 已完成后）

```
# Realign Dry-Run Report

扫描：3 个产物（A 类 2 / B 类 1）

## 差距总览

| 产物 | spec_version | 状态 | additive | restructuring |
|---|---|---|---|---|
| docs/devdocs/02-system-design.md | design.v2 | current | 0 | 0 |
| docs/devdocs/04-dev-tasks.md | tasks.v1 | current | 0 | 0 |
| docs/devdocs/05-insights.md | ins.v1 | current | 0 | 0 |

## 建议动作

无差距。幂等校验通过。
```

二次调用无新差距 → no-op，验证幂等性。

## realign-log 格式

每次 realign 完成后，在产物尾部追加：

```markdown
## Realign Log

| 时间 | 从 spec_version | 到 spec_version | 补齐项（additive）| 重构项（restructuring）| 触发者 |
|---|---|---|---|---|---|
| 2026-04-22T10:30+08:00 | design.v1 | design.v2 | SOLID 校验表、ADR"升级原因" | — | /pipeline realign |
```

dev-workflow 的 realign 在任务正文追加一行：`Realigned-From: <old_spec> at <iso-timestamp>`，原证据保留。

## 安全不变量（realign 必须遵守）

- ❌ **不**破坏原完成证据（AC 表、外审记录、测试证据一律保留）
- ❌ **不**修改已合规段落（只追加/重构差距项）
- ❌ **不**并入 dev-workflow 的续做信号（语义污染）
- ❌ **不**在 headless 模式隐式触发 realign（须明确要求回扫）
- ✅ 所有 restructuring 项必须 `⚠️ 必须确认`
- ✅ 工作区必须洁净才能执行 realign（同续做约束）
- ✅ 每 skill 阶段单独 commit，便于回滚

## 一次性升级提示（阶段 3）

`pipeline` 阶段检测完成、返回路由建议之前，跑 `health-lint --report drift` 做轻量检查。

### 触发流程

```text
1. 检查 .devdocs-realign-ack 标记
     ├── 存在且未失效 → 跳过提示（用户已做决策）
     └── 不存在或失效 → 继续 step 2
     │
2. 跑 `python3 <pipeline_dir>/scripts/health-lint.py --report drift --target <项目根>`（只读）
     │
3. counts 里 drift > 0 或 legacy > 0
     ├── 是 → 打印提示（见下），继续原路由（不阻塞）
     └── 否 → 跳过
```

### 提示格式

```
ℹ️ 规范升级提示
   检测到 <N> 个产物按旧规范生成（drift: <X>, legacy: <Y>）
   可先预览差距、按新规范查漏补缺，或明确拒绝整仓升级并记录决策。
   预览或仅本次跳过不会关闭后续提示。
```

### `.devdocs-realign-ack` 标记

- 位置：仓库根目录，git 管理
- 内容（YAML）：`{ acked_at: <iso-ts>, acked_decision: realign|no-realign, acked_drift_count: <N>, acked_spec_versions: {design: design.v1, req: req.v1, ...} }`
- 仅整仓规范回扫完成或用户明确拒绝整仓升级并同意记录时，按 [ledger/state-writers](../../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义) 写入，无权时交回派你的会话。局部对齐不写。超出授权的持久决策按 [task/consent-at-action](../../shared/constraints.md#最小握手协议) 当场确认。

### 标记失效（自动重新提示）

当以下任一条件成立时，旧 ack 失效、重新提示：
- 任一 skill 的 spec_version 常量 bump（`acked_spec_versions` 记录与当前常量不一致）
- 新增 drift 产物（`drift_count` 数值变大）

用户不需要手动删除 ack，机制自动处理。

## 与 retrofit 的边界

> 判据只有一个：产物有没有有效的 `spec_version`。现役各 skill 的产物模板都已带 frontmatter 与 `spec_version`；没有的一律是存量产物，归 retrofit。

| 场景 | 归属 |
|---|---|
| 无 keel → keel 首次化 | **retrofit**（现状不变） |
| 产物无 frontmatter 或无 `spec_version`（**基线项目除外**：有 `00-baseline.md` 且无 `01`~`04` 时属终态，retrofit 会驳回） | **retrofit**（M1 流程） |
| 已合规 keel + 单个 skill 的 spec_version 升级 | **realign**（本契约） |
| 已合规 keel + 跨多 spec 大版本升级 | pipeline 依次调度各 skill realign |
| 产物 frontmatter 标 `legacy` | 归 retrofit 处理 |
| 有 frontmatter 与有效 `spec_version`，但正文缺 F/REQ/AC 编号 | **realign 只报告**，⛔ 不补编号（`realign/no-business-rewrite`）；要补由用户决定走 retrofit 版本迁移 |

## 与 codebase-insight 的关系

`docs/codebase-insight.md`（retrofit 只读盘点产物）有独立的 `schema_version + commit_hash` 失效机制，**不纳入** realign 编排。但 `health-lint --report drift` 会读取其 `schema_version` 并在 `codebase_insight` 字段单列报告；「代码改没改」的判据只在 [retrofit 只读盘点](../../retrofit/references/codebase-insight.md#缓存机制)。
