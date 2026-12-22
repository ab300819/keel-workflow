# Realign Scope Health（文档健康度主动审查）

> 用户要求检查文档健康时，默认只扫描，把报告呈给用户。

## 目录

- 定位
- 三大健康维度
- 范围与工具参数
- Dry-run 阶段
- AskUserQuestion 触发点
- Apply 阶段
- 输出契约
- 与其他 scope 的边界
- 幂等性

## 定位

文档健康回扫覆盖三大维度，把 verify 和 sync 的检查结果汇总成一份报告呈给用户。

健康回扫只检查**当前规范下产物是否健康**，不做规范升级、不做目录迁移。

> **推/拉两个触发点**（解决"规则实装但没人跑"的断层）：
> - **拉（全量）**：用户明确要求文档健康回扫 —— 本文件定义的完整 3 维扫描。
>   ⛔ project scope 的 11 条 lint rule 中 9 条**已有可执行实现**，先跑 [`../scripts/health-lint.py`](../scripts/health-lint.py)，
>   不要逐条人肉扫；余下 2 条（`design/adr-only-revision` / `submodule/pointer-drift`）脚本未实现，列为人工审查项
>   （判据见 [health-lint-implementation.md](health-lint-implementation.md)）。
> - **推（会话启动提示）**：会话启动 hook `devdocs-layout` 跑 health-lint，命中 `layout/*`、`health/dead-link`、`state/total-size-cap`、`state/line-length-cap` 时一行非阻塞提示来跑全量；有 `.health-baseline.yml` 时按 `--since-baseline` 过滤。OpenCode 无会话启动注入通道，收不到。

引用关系：

| 文件 | 本 spec 的使用方式 |
|------|-------------------|
| [realign.md](realign.md) | 继承 realign 安全不变量、yaml-summary-v1 汇总方式 |
| [health-lint-implementation.md](health-lint-implementation.md) | 调用 [新增] lint rule；rule 清单以该文件 Rule 集表为权威 |
| `../../sync/references/health-scoring.md` | 6 类偏差评分作为子项 |
| [verify](../../verify/SKILL.md#选择阶段) | 按需委托 schema 漂移、文档对齐、运行与验收 |
| `../../agent-memory/templates/devdocs-state-template.md` | 占位 prose 边界约束（forbidden 字段） |
| `../../shared/constraints.md` | 继承 `⛔` / `⚠️` 门控、AskUserQuestion、yaml-summary-v1 |

## 三大健康维度

| 维度 | 检查内容 | 依赖能力 | 状态 |
|------|----------|----------|------|
| a 结构正确性 | frontmatter 必填字段、spec_version 当前性、设计文档 ADR ↔ 正文同期修订、子模块指针一致性（仅 shell 拓扑）、布局清单中未登记路径（`layout/unknown-path`）| verify（schema 漂移）（[现状]）+ `design/adr-only-revision`（[新增]，人工审查）+ `submodule/pointer-drift`（[新增]，仅 shell，人工审查）+ `layout/unknown-path`（[新增]）| [新增] |
| b 索引/链接正确性 | 编号引用文件存在性 + 追溯矩阵完整性 + 分册未在主文件登记（`layout/unregistered-split`）| sync trace（[现状]）+ `health/dead-link`（[新增]）+ `layout/unregistered-split`（[新增]）| [新增] |
| c 过大文档识别（含 state-hygiene 子项）| size 三档（byte 阈值 / 单行长度）+ state-hygiene（内嵌禁用模式）+ 布局清单体积上限（`layout/size-cap`）| `state/total-size-cap` + `state/line-length-cap` + `state/forbidden-content` + `layout/size-cap`（[新增]）| [新增] |

> **原维度 d「SSOT 遵从」与维度 e「三层分离自动检测」均已废弃**（不再保留为 FUTURE）：维度 d 依赖已删除的 layout.v2 ssot-lint，无检测对象；三层分离（决策/执行/数据）作为原则已由编号文件结构 + `state/*` 症状规则部分承载（`design/adr-only-revision` 为人工审查），无需独立的关键词扫描维度；审查时作**人工尺子**使用。权威见 [shared/constraints.md §9 分层记忆原则](../../shared/constraints.md#9-分层记忆原则决策--执行--数据三层分离)。
>
> [新增] rule 各查什么、报了怎么办、脚本怎么跑见 [health-lint-implementation.md](health-lint-implementation.md)（rule 清单与维度归属以该文件 Rule 集表为权威；已实现规则的判定以脚本为准，`design/adr-only-revision` 与 `submodule/pointer-drift` 按该文件的人工审查判据）。

## 范围与工具参数

将用户要求转为 [health-lint.py](../scripts/health-lint.py) 的工具参数，不要求用户输入参数：

| 用户要求 | 工具参数 |
|---|---|
| 指定项目根或 docs/devdocs/ | `--target <项目根>`（先归一化路径） |
| 仅检查指定规则 | `--fix <rule_id>`（只筛选，不执行修复） |
| 首次建立基线 | `--baseline-init`（写入快照，不报告违规） |
| 仅检查 git diff HEAD 变更文件 | `--changed-only` |
| 只报告基线之后新增违规 | `--since-baseline` |

默认只预览（dry-run），即使指定规则也不修复。明确要求修复（apply）时按下文执行，限定了规则则只处理该规则。严格零写入、只修自动项由编排层处理。

## Dry-run 阶段

### 只读边界

dry-run **不写入任何文件**（不动 docs/devdocs/、不动 git），报告（内容见下文）直接呈给用户。

### 扫描范围

| 来源 | 用途 |
|------|------|
| `docs/devdocs/**/*.md` | 主扫描对象（A 类主链路 + B 类旁路）；`archive/` 只贡献编号定义，自身违规不报 |
| `.claude/rules/devdocs-state.md` | 维度 c 中 `state-size` / `state-forbidden-content` 专属扫描 |
| `docs/devdocs/**`（**全部文件**，含 `.yaml` / `.txt`，⛔ 跳过 `archive/`）| `layout/*` 三条规则专属扫描（`collect_all()`，⛔ 与喂编号索引的 `collect_files()` 分开）|

### 执行步骤

1. 归一化 `repo_root` 与 `docs_root`。
2. 委托 verify，握手 `task` 写「schema 漂移」（只读），获取维度 a 数据。
3. 调用 `/sync` audit 计算（只读复用 `health-scoring.md`），获取既有 6 类偏差作为维度 b 子项。
4. 执行 health-lint [新增] rule（清单见 [health-lint-implementation.md](health-lint-implementation.md)）：
   - `state/total-size-cap` + `state/line-length-cap` + `state/forbidden-content` → 维度 c
   - `health/dead-link` → 维度 b
   - `id/unknown-prefix` → 维度 b（⚠️ 非阻断提示；check 计数单位为「出现过的 prefix 数」，⛔ 不按 occurrence 计，也 ⛔ 不与 dead-link 的引用组数相加）
   - `design/adr-only-revision` → 维度 a（基于 git 历史扫描最近 30 天 commit），人工审查
   - `submodule/pointer-drift` → 维度 a（仅 shell 拓扑；`inline` 报 not_applicable，判据见 health-lint-implementation.md 该 rule 的适用性门），人工审查
5. 向用户呈现报告 + 下一步建议。

### 报告内容

报告包含以下结构化内容 + Markdown 说明：

```yaml
scope: health

dimensions:
  a_structure:
    schema_drift_count: <N>
    legacy_count: <N>
    adr_only_revision_commits: []  # design/adr-only-revision 命中的 commit 列表
    findings: []
  b_index_links:
    dead_links: []
    orphan_ids: []
    unknown_prefixes: []          # id/unknown-prefix 聚合 finding（⚠️ 提示，不计入阻断）
    trace_gaps: []
  c_oversize:
    violations:
      - rule_id: state/total-size-cap | state/line-length-cap
        file: <path>
        actual: <value>
        threshold: <value>
        severity: blocker | warning
        route_to_scope: health | spec | manual  # health scope 是否能直接修复
        route_recommended: <下一步建议字符串，如 "执行文档健康回扫修复">
        route_note: <可选；解释为何跨 scope，如 "归档减量走 sync 归档">

auto_fixable:
  - rule_id: <rule>
    file: <path>
    proposed_action: <describe>

manual_decisions:
  - id: <stable-id>
    kind: archive-target | restatement-extract | state-prose-trim
    prompt: <AskUserQuestion prompt>
    options: []
    status: pending
```

字段规则：

- `auto_fixable` 列出修复可直接处理的项。
- `manual_decisions` 必须在修复前问完，否则 ⛔。
- 每条 violation 必须含 `route_to_scope`；非 `health` 路由的违规由 health 仅报告、不修复，由 `next_recommended` 引导对应 scope。

`route_to_scope` 取值规则：

| 违规 rule | route_to_scope | 修复路径 |
|----|----|----|
| health-lint 全部 rule（清单见 [health-lint-implementation.md](health-lint-implementation.md) Rule 集表；`submodule/pointer-drift` 仅 shell 拓扑适用）| `health` | 健康回扫直接处理（`health/dead-link` 手动修复；`submodule/pointer-drift` 不可自动修复，分叉情形需 AskUserQuestion）|
| `schema_drift_count > 0` | `spec` | 补 frontmatter 走 spec scope |

## AskUserQuestion 触发点

| 决策 | 触发条件 | 问询要求 |
|------|----------|----------|
| 归档目标 | `state/total-size-cap` 违规 + 需要把内容拆出 | 展示拟归档段落 + 拟目标文件（task / ADR / archive），3 个候选 |
| state prose 修剪 | `state/forbidden-content` 检出 commit/LOC/codex 分数 | 展示违规片段 + 拟保留占位形态，确认动作 |
| 跨产物影响 | 维度 b 死链涉及多个产物 | 展示受影响产物列表，确认是否一并修复 |
| 待分类文件归属 | `layout/unknown-path` 检出 | 展示文件名 + 清单中相近的路径模式候选（≤3 个）+「移出 devdocs」选项；⛔ 判不出归属时不得代为猜测 |

修复遇到 `pending` 决策必须暂停问询；headless 场景不得跳过，只能返回 `status: partial` 或 `interrupted`。

## Apply 阶段

### 入口前置条件

修复必须满足：

1. 工作区洁净。
2. 重跑 dry-run 的同一套扫描，以本次结果为准（⛔ 不沿用早先扫描的结论）。
3. `manual_decisions` 已问完：同一会话里已答、且本次重扫中对象、拟执行动作与目标都没变的沿用；新增或有变化的重新问；已消失的跳过。或用户明确只修 `auto_fixable`。

任一不满足 → `⛔ 禁止继续`，先洁净工作区或补齐决策。

### 修复路径

按维度顺序、每项独立 commit：

#### Phase 1：归档移位（`layout/*`）

- 仅一种动作 `git mv`：**归档移位**（把 `*-archive.md` 移进 `archive/`）。
- ⛔ **移位必须同批更新所有指向它的引用**。实证：某项目的一份清单文档被 `04-dev-tasks.md` 链接，只 `git mv` 即制造死链。
- ⛔ **仅移动无法闭合的项单列**：补登记（`unregistered-split`）要编辑正文、集中→资源目录转换是内容迁移——两者均超出「只做归档移位」授权，列清单逐项问用户。
- ⛔ `layout/unknown-path` **不自动动手**，一律走 `AskUserQuestion`。

#### Phase 2：维度 c 自动归档（state-size / size-cap）

- 对 `state/total-size-cap` 违规：将超长行按 task ID 拆出，明细落到 `audit/T-xxx/` 或 ADR 对应文件（依据 manual_decision），主文件保留 ≤200 字符占位。⛔ 不手改 `04-dev-tasks.md` 生成区与 `backlog.md`（由 keel 生成，见 [constraints.md § keel 工具](../../shared/constraints.md#keel-工具)）。
- `state/line-length-cap` 违规：换行重排，不删除内容。

#### Phase 3：维度 b 死链处理

- 死链 → 用户确认是否补建目标文件 / 删除引用 / 标 `[FUTURE]`。
- 孤立编号（仅在文档中被引用但无定义）→ 在产物中补登记，或删除该引用。

#### Phase 4：维度 a 结构补齐

- 转交 pipeline 做[规范回扫](realign.md)，不在本 scope 直接 bump frontmatter。

#### 复查（⛔ 必须执行）

apply 全部 Phase 完成后**重新全量 dry-run**，比对各 rule 计数。

⛔ 不接受修复后估算的计数——实证：某次 realign 报告写的就是估算值，
而当次 apply 后 state 又涨回 58 KB，估算掩盖了未收敛的事实。

### Apply 失败处理

- 任一 Phase ⛔ → 暂停，提示 `git reset --hard <pre-apply-commit>` 或追加修复 commit。
- 不允许 amend 已提交 Phase 历史。

## 输出契约

预览与修复完成后均返回 yaml-summary-v1：

```yaml
skill: pipeline
status: success | partial | failed | interrupted
summary:
  headline: "health audit completed, blocker=<N> warning=<N>"
  details:
    scope: health
    violations_by_severity:
      blocker: <N>
      warning: <N>
    auto_fixed: <N>
    manual_pending: <N>
blockers: []
output_files: []   # dry-run 与无改动的 apply 为空；有改动的 apply 列实际改动的文件
new_ids: {}
next_recommended:
  skill: pipeline
  args: <按违规分布动态生成，规则见下>
```

**`next_recommended` 生成规则**（避免误导用户以为 health 能修复跨 scope 违规）：

| 违规分布 | next_recommended.args |
|---|---|
| 仅 health 路由违规 | `"执行文档健康回扫修复"` |
| 仅跨 scope 违规（无 health 路由） | 取占比最高的 scope，如 `"执行规范回扫补齐"` |
| 混杂 health + 跨 scope | `"执行规范回扫补齐，之后执行文档健康回扫修复"`（按拓扑顺序 spec → health） |
| 0 违规 | `null` |

⛔ `route_to_scope: manual` 的违规不生成推荐动作：只在报告里列为人工修复项，上表按「不计入跨 scope」处理。

状态语义：

| status | 含义 |
|--------|------|
| `success` | dry-run 报告生成完毕或 apply 全部修复完成 |
| `partial` | apply 部分完成，仍有 `manual_pending` 或 skipped Phase |
| `failed` | 扫描或修复出错，已给出回滚指引 |
| `interrupted` | 用户暂停 AskUserQuestion 或主动取消 |

## 与其他 scope 的边界

- 维度 a 的 spec_version 差距 → 仅报告，**不补齐**；补齐走规范回扫（沿用现有 realign 主流程）。
- 维度 c 中单文件超体积上限（`layout/size-cap`）→ 仅报告，**不拆分**；历史内容归档走 sync 归档，活跃内容走各 skill 拆分规则，四类双形态资源的集中文件建议转资源目录。
- 维度 b 的死链 → 仅报告、人工修复。
- 本 scope 自身只负责：可逆的小范围修复（state 修剪、引用替换、死链标注）。

## 幂等性

- 源文件与扫描参数不变时，二次 dry-run 各 rule 计数一致。
- 再次请求相同修复时以本次重扫为准，已消失的项不产生修改。
- 多次指定同一规则修复不应产生重复修复 commit。
