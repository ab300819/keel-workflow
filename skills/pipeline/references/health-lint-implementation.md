# Health Lint Implementation（health scope 可执行 lint rule 集）

> 把 [realign-scope-health.md](realign-scope-health.md) 维度 a/b/c 的检测要求落地为 lint rule。
>
> 本文件 11 条 rule：5 条 **project scope**（布局清单一致性、设计修订、子模块指针），
> 6 条 **skill-library scope**（`flag/dangling-reference` + `skill/*`，⛔ 扫描对象不同，走 `--skills-dir`）。
>
> **9 条的判定以脚本 [`../scripts/health-lint.py`](../scripts/health-lint.py) 为准**，本文只写每条查什么、报了怎么办；阈值、正则、输出格式不在本文复述。余下 2 条脚本未实现，属人工审查，本文给出审查判据。

## 定位

| 治理对象 | 文件 |
|---------|------|
| pipeline 的文档健康回扫入口与执行阶段 | [realign-scope-health.md](realign-scope-health.md) |
| **本文件**：rule 清单、怎么跑脚本、每条报了怎么办、2 条人工审查 rule 的判据 | health-lint-implementation.md |
| 既有偏差评分 | `../../sync/references/health-scoring.md` |

编号引用与追溯不在这里：引用的编号是否存在由 `keel doc check` 查，追溯缺口由 `keel trace` 查。

## Rule 集（11 条）

| rule_id | 严重度 | 维度 | 适用 | 自动修复 |
|---------|--------|------|------|---------|
| `design/adr-only-revision` | ⚠️ | a 结构正确性 | v1+v2 | ❌（语义判断必须 manual）|
| `submodule/pointer-drift` | ⛔ / ⚠️ | a 结构正确性 | v1+v2（仅 shell）| ❌（manual_decision）|
| `flag/dangling-reference` | ⚠️ | b 索引/链接 | **skill 库**（非项目）| ❌（manual_decision）|
| `skill/size-cap` | ⛔ | a 结构正确性 | **skill 库** | ❌（manual_decision）|
| `skill/name-mismatch` | ⛔ | a 结构正确性 | **skill 库** | ❌（manual_decision）|
| `layout/unknown-path` | ⚠️ | a 结构正确性 | v1+v2 | ❌（manual_decision）|
| `layout/unregistered-split` | ⚠️ | b 索引/链接 | v1+v2 | ❌（manual_decision）|
| `layout/size-cap` | ⚠️ | c 过大 | v1+v2 | ❌（manual_decision）|
| `skill/dead-link` | ⚠️ | b 索引/链接 | **skill 库** | ❌（manual_decision）|
| `skill/retired-term` | ⚠️ | a 结构正确性 | **skill 库** | ❌（manual_decision）|
| `skill/spec-version-sync` | ⛔ | a 结构正确性 | **skill 库** | ❌（manual_decision）|

> `design/adr-only-revision` 与 `submodule/pointer-drift` 脚本未实现（输出 `not_implemented`），属人工审查：健康回扫报告列为人工审查项，判据见下文，⛔ 不当作 pass。⚠️ skill 库的 6 条走 `--skills-dir`，**不在**文档健康回扫的 5 条之内。`submodule/pointer-drift` 仅在 shell 拓扑下生效，`inline` / `linked` 项目不适用。`layout/*` 三条按 [布局清单](../../shared/devdocs-layout.json)判定，发现里自带处置建议，本文不另设详情节。

## 怎么跑

**⛔ 先跑脚本，不要逐条人肉扫。** 脚本零依赖，参数以 `--help` 为准。

```bash
python3 <skill_dir>/scripts/health-lint.py --target <项目根> [--fix=<rule_id>]
python3 <skill_dir>/scripts/health-lint.py --skills-dir <skills/>
```

| 入口 | 用途 |
|---|---|
| `--target <根>` | project scope 中脚本已实现的 3 条（`layout/*`） |
| `--skills-dir <skills/>` | skill 库的 6 条（`flag/dangling-reference` + 5 条 `skill/*`）；⛔ 与 `--target` 互斥 |
| `--fix=<rule_id>` | 只跑指定 rule |
| `--report drift` | 查询模式，见 [§ 查询模式](#查询模式) |
| `--selftest` | 内置夹具自检；改脚本后必跑（`bash scripts/check-python.sh` 已包含）|

- 脚本每次都在 stderr 打印 `not_implemented(v1): design/adr-only-revision, submodule/pointer-drift`，⛔ **不得当作 pass**，这两条列为人工审查项。
- 发现逐条输出到 stdout，字段固定为 `rule_id / severity / file / line / actual / threshold / message / context / fix_suggestion`；规则专属的信息（子类型、命中的模式、拆分锚点）写在 `message` 与 `context` 里。
- `docs/devdocs/` 不存在时直接退出 0。
- 脚本不自动修复。要修复，请让 pipeline 执行文档健康回扫修复，见 [realign-scope-health.md](realign-scope-health.md)。

### 退出码

| 退出码 | 含义 |
|--------|------|
| 0 | 无违规 |
| 1 | 只有 ⚠️ |
| 2 | 有 ⛔；⚠️ 命令行参数写错也是 2，看 stderr 区分 |
| 3 | lint 自身错误，看 stderr；`layout/clause-unavailable` 是读不到[布局清单](../../shared/devdocs-layout.json)，核对插件安装是否完整 |

人工审查的两条 rule 审出问题时按各自的严重度并入结论：`submodule/pointer-drift` 的分叉是 ⛔，其余成因与 `design/adr-only-revision` 是 ⚠️。

### 查询模式

`--report drift --target <根>` 只读输出 YAML（字符串值一律双引号，空值 `null`，`drift_score` 不舍入）：`artifacts`（`file/expected/actual/state`）、`counts`、`drift_score`。常量取自插件 `skills/**/references/realign.md` 的 `` **`name.vN`** ``；产物按文件名对应 `req/design/test/tasks/baseline/backlog`（扫 `docs/devdocs/` 顶层，另收 `backlog/*.md` 里带 `spec_version` 的旧分册，无版本字段的详情页跳过）。`state`：`current`（相等）、`drift`（值为同名前缀的 `<name>.v<数字>` 且版本号更低）、`legacy`（无 `spec_version`、值无法解析或前缀与常量名不一致）、`ahead`（同名且版本号更高，数值比较）。`drift_score = current/(current+drift+legacy)`，`ahead` 不计；分母 0 且有 `ahead` 为 `null`，无产物为 `1.0`。`docs/codebase-insight.md` 存在时另列 `codebase_insight`，只比 `schema_version`（期望值运行时读自 `skills/retrofit/references/codebase-insight.md`，读不到为 `null`）、不计入 `counts`。退出码：全 current 0，否则 1（`codebase_insight` 不影响退出码）。`codebase_insight` 状态：产物缺 `schema_version` 为 `legacy`，真源读不到而产物有版本为 `drift`，两边有值且相等才 `current`。

---

## Rule 详情

### skill 库的 6 条

扫 skill 库自身，不扫用户项目；本仓编辑 `skills/**/*.md` 后由 `hooks/skill-flag-lint` 自动跑。

| rule_id | 查什么 | 报了怎么办 |
|---|---|---|
| `skill/size-cap` | `SKILL.md` 超过 [AGENTS.md](../../../AGENTS.md) 的行数上限 | 把细节下沉到 `references/` |
| `skill/name-mismatch` | 目录名 ≠ frontmatter `name`，或目录缺 `SKILL.md` | 改成一致（安装按 `name` 复制整个目录，跨 skill 相对引用依赖它）|
| `skill/dead-link` | 仓内相对链接（`./` `../` 开头）目标不存在；`templates/` 不查（模板里的路径按产物落点算）| 修正路径；确为示例时行内加 `<!-- health-lint-disable-line skill/dead-link -->` |
| `skill/retired-term` | 出现已删除机制的说法（词表是脚本里的 `RETIRED_TERMS`）| 改掉说法。删机制时把它的专有词加进词表；确需保留的行加 `<!-- health-lint-disable-line skill/retired-term -->` |
| `skill/spec-version-sync` | 模板（`templates/**/*.md`）或 `keellib/*.py` 里写出的 `spec_version: name.vM` 与 `realign.md` 当前常量 `name.vN` 不一致（无对应常量的前缀跳过；`references/` 不查）| 把产物出处改成常量值；若是升版本，先在 `realign.md` 升常量并补升级说明 |
| `flag/dangling-reference` | 某 skill 文档里写了 `/<别的 skill> --flag`，而目标 skill 目录里搜不到这个 flag | 改成现存的 flag 或删掉引用；否定句式的反例行内加 `<!-- health-lint-disable-line flag/dangling-reference: <理由> -->` |

`flag/dangling-reference` 为什么需要：子指令没有解析器，flag 打错、改名、删除都不会有任何东西报错。已知盲区：skill 引用自己的 flag 必然通过，只能查跨 skill 的引用。

### `design/adr-only-revision`

**目的**：找出「登记了架构决策，02 正文却没跟着改」的提交。脚本未实现，按下面的判据人工审查。

**范围**：进行中的需求分支。没有 02（没开需求、只修缺陷、轻量入口）就记「不适用」。

**怎么查**：

1. `git log <主分支>..HEAD --name-status -- docs/devdocs/records/adr docs/devdocs/02-system-design*.md`，找出新增决策，或把决策改成「已采纳」「已取代」的提交。
2. 同一分支上，02 主文件或任一分册有对应的正文改动，就算对齐，不要求在同一个提交里。
3. 没有对应改动的，读这条决策的 `why`、`constrains`：02 里有它推翻或改变的内容 → 报 ⚠️，交用户判断是漏改还是不用改；它本来就不落在 02（护栏、流程约定、只补记理由）→ 不报。

**报告**：决策编号、登记它的提交、02 里该改的章节。漏改的走 system-design 增量设计补正文。

它只查决策和 02 是否对得上；需求和设计是否对得上归 [verify（文档对齐）](../../verify/references/consistency.md#文档对齐)，那边引用本条，不重复写判据。

---

### `submodule/pointer-drift`

**目的**：检测外壳仓记录的子模块指针与子模块实际状态不一致，防止「代码已提交但追溯链断裂」静默累积。

**检测对象**：握手 `workspace_context.code_roots` 里的每个 `path`（⛔ 不自行读声明文件、不解析 `.gitmodules`，见 [shared/constraints.md](../../shared/constraints.md) `workspace/context-over-declaration`）。

**适用性门**：`workspace_context.mode` 为 `inline` 或 `linked`，或字段缺失 → 输出 finding `{ status: not_applicable }`，早退。`linked` 的代码根不归本仓所有、无 gitlink，指针漂移概念不适用。

**判据**：对每个路径跑 `git submodule status`，按首字符分派；命中 `+`（有漂移）再用 `git -C <path> merge-base --is-ancestor <recorded> <actual>`（及反向）判祖先关系区分成因：

> ⛔ **进入祖先关系判定前必须先做显式相等门**：`recorded == actual` → 直接 pass，不进 is-ancestor 分支。理由：`git merge-base --is-ancestor X X` 退出码为 0（commit 是自己的祖先），所以一旦首字符分派没命中（解析写错、或实现跳过该步），正常的一致情形会被误判为「漏 bump」假阳性。首字符是 `git submodule status` 输出的**前导空格**，从文本里抠它容易出错（实测踩点：BSD `od -c` 把空格渲染成字面空格、GNU 渲染成 `sp`，据此写的解析在两平台行为不同）。加这道门后判定与首字符解析方式无关。

| 首字符 | 成因 | 严重度 |
|---|---|---|
| ` `（空格）| 一致 | pass |
| `-` | 未初始化 | ⚠️ warning |
| `+`，子模块领先记录（`is-ancestor recorded actual` 成立） | 漏 bump | ⚠️ warning |
| `+`，记录领先子模块（反向 `is-ancestor` 成立） | 未 update（本地滞后） | ⚠️ warning |
| `+`，两方向都不成立 | 分叉（互无祖先关系） | ⛔ blocker，须 AskUserQuestion 人工裁定，不自动选 |

**修复路径**：**不可自动修复**。三种成因的具体处置命令见 [workspace-topology/references/migration.md § 指针漂移修复](../../workspace-topology/references/migration.md#指针漂移修复)（本文不重复）。

**误报与边界**：

- 子模块目录为空（未 `submodule update --init`）→ 报 ⚠️ 而非 ⛔，因为这是本地环境问题不是仓库问题；不与 [workspace-topology/references/protocol.md § 校验规则](../../workspace-topology/references/protocol.md#3-校验规则fail-closed) 的 ⛔ 冲突——那条是**运行时校验门**（要用代码根干活，目录空了就得停），本 rule 是**只读扫描**报告，适用范围不同
- 素材 / vendor 子模块**不扫**——它们本就不在 `workspace_context.code_roots` 里，本 rule 看不到
