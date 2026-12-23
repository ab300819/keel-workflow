# devdocs 布局清单

> **本文件是 `docs/devdocs/` 里「允许存在什么」的单一真源。**
> 消费方：`health-lint.py`（运行时解析本表）· 各产出 skill（落盘路径权威）。
>
> ⛔ **任何 skill 新增一种 devdocs 产出，必须先在本表登记。** 历史教训：`verify-report.md` /
> `readiness-report.md` 等都是各 skill 自己长出来的，从没人汇总，
> 于是 `docs/architecture.md` 的文件结构块只列 10 项而实际有 ≥18 种。

## 路径模式语法

| 记法 | 含义 |
|---|---|
| `{a,b,c}` | 择一 |
| `<N>` | 一个或多个数字 |
| `<slug>` | 标识符片段（字母/数字/下划线/连字符）|
| `<any>` | 除 `/` 外任意字符（宽松兜底，用于时间戳等不受上面几种约束的片段）|
| `**/` | 任意层级目录（含零层）|
| 其他 | 字面量 |

主文件列填 `—` 表示**无主从关系**。⛔ 只有生产方明确声明过分册的才填主文件；
⛔ 不得靠文件名连字符反推（`05-refactor-audit.md` 反推会去找不存在的 `05-refactor.md`）。

## 编号与项目状态

- **01～04** 依次是需求 `01-requirements.md`、设计 `02-system-design.md`、用例 `03-test-cases.md`、任务 `04-dev-tasks.md`，各含下表登记的分册。
- **05 不是一份文件**，是四类互不相干的记录：测试报告 `05-test-report.md`、缺陷日志 `05-bugfix-log.md`、洞察日志 `05-insights.md`、重构记录 `05-refactor-*.md`。提到 05 时写全文件名。
- **基线项目**：有 `00-baseline.md` 且没有 `01-requirements.md`。项目已接入 keel，但还没有可挂新需求的目标；02～05 等其他文件不影响判定。

## 清单

| 相对路径模式 | owner | 主文件 | 体积门 |
|---|---|---|---|
| `00-baseline.md` | retrofit | — | 拦 |
| `00-retrofit-report.md` | retrofit | — | 拦 |
| `00-context.md` | 已废弃（旧版产物，会话启动提示删除）<!-- health-lint-disable-line skill/retired-term --> | — | 拦 |
| `00-progress-report.md` | sync | — | 拦 |
| `00-feature-log.md` | pipeline | — | 只警告 |
| `01-requirements.md` | requirements | — | 拦 |
| `01-requirements-{entries,stories,nfr}.md` | requirements | `01-requirements.md` | 拦 |
| `02-system-design.md` | system-design | — | 拦 |
| `02-system-design-{api,data}.md` | system-design | `02-system-design.md` | 拦 |
| `03-test-cases.md` | verify | — | 拦 |
| `03-test-{unit,integration,e2e}.md` | verify | `03-test-cases.md` | 拦 |
| `04-dev-tasks.md` | system-design | — | 拦 |
| `04-dev-tasks-<slug>.md` | system-design | `04-dev-tasks.md` | 拦 |
| `05-bugfix-log.md` | bugfix | — | 拦 |
| `05-insights.md` | requirements | — | 拦 |
| `05-test-report.md` | verify | — | 拦 |
| `05-refactor-{audit,plan,report,rewrite}.md` | refactor | — | 拦 |
| `backlog.md` | backlog | — | 只警告 |
| `verify-report.md` | verify | — | 拦 |
| `readiness-report.md` | verify | — | 拦 |
| `patterns/<slug>.md` | sync | — | 拦 |
| `adr/ADR-<N>.md` | system-design | — | 拦 |
| `adr/index.md` | system-design | — | 拦 |
| `insights/INS-<N>.md` | requirements | — | 拦 |
| `insights/index.md` | requirements | — | 拦 |
| `bugs/**/BUG-<N>.md` | bugfix | — | 拦 |
| `bugs/**/index.md` | bugfix | — | 拦 |
| `backlog/<slug>.md` | backlog | — | 拦 |
| `backlog/index.md` | backlog | — | 拦 |
| `requirements/F-<N>.md` | requirements | — | 拦 |
| `requirements/index.md` | requirements | — | 拦 |
| `archive/index.md` | sync | — | 只警告 |
| `archive/{01-requirements,02-system-design,03-test-cases,04-dev-tasks}-archive.md` | sync | — | 只警告 |
| `archive/releases/**/<slug>.md` | sync | — | 只警告 |
| `archive/**/<any>.md` | sync | — | 只警告 |
| `audit/<slug>-external-review.yaml` | dev-workflow | — | 拦 |
| `audit/<slug>-external-review-realigned-<any>.yaml` | dev-workflow | — | 拦 |
| `audit/**/<slug>.txt` | dev-workflow | — | 拦 |
| `audit/<slug>/review.diff` | dev-workflow | — | 拦 |
| `audit/<slug>/external-review.yaml` | dev-workflow | — | 拦 |
| `.health-report.md` | pipeline（已废弃：健康回扫不再落报告文件，存量文件可删）| — | 拦 |
| `.realign-plan.md` | pipeline（已废弃：产出它的 layout scope 已随 layout.v2 删除，存量文件可删）| — | 拦 |
| `.batch-checkpoint.json` | dev-workflow | — | 拦 |
| `.runlog.yaml` | 编排层（已废弃：runlog 规则 2026-11 按自带死期删除，存量文件可删）| — | 拦 |
| `state/tasks/T-<N>.json` | keel | — | 拦 |
| `state/backlog/<slug>.json` | keel | — | 拦 |
| `state/meta.json` | keel | — | 拦 |
| `state/gates.json` | keel | — | 拦 |
| `audit/T-<N>/ledger-record.md` | keel | — | 拦 |
| `audit/migration-v3.md` | keel | — | 拦 |
| `audit/migration-v3-backlog.md` | keel | — | 拦 |
| `audit/**/<any>.md` | dev-workflow | — | 拦 |

「体积门」列：`拦` 表示超限须拆分；`只警告` 仅限只追加的 `archive/**`、`00-feature-log.md`、`backlog.md`。

## 拆分形态

主文件只留概览与分册索引，内容只出现在一个文件；超限按本表该文件的分册行或资源目录形态拆，无形态先登记。

## 双形态存储：集中文件 vs 资源目录

ADR / INS / BUG / Backlog 四类资源**两套形态都合法**，上表各登记两行。

| 资源 | 集中形态 | 资源目录形态 |
|---|---|---|
| ADR | 设计文档的 ADR 节 | `adr/ADR-<N>.md` + `adr/index.md` |
| INS | `05-insights.md` | `insights/INS-<N>.md` + 索引 |
| BUG | `05-bugfix-log.md` | `bugs/BUG-<N>.md` + 索引 |
| Backlog | `backlog.md` | `backlog/<slug>.md` + 索引 |

⚠️ 资源目录形态由本清单登记；四个生产方 skill（system-design / requirements / bugfix / backlog）正文未声明该形态，已知缺口，⛔ 本清单不代表生产方已支持。

**判据是规模，不是对错。** 实测：一个 360 md 的项目有 `bugs/` 122 文件、`insights/` 33、
`adr/` 30，集中文件全缩成 1~2 KB 指针并自留说明「本文件已采用一文件一资源结构」；
另一个 22 md 的项目，`05-bugfix-log.md` 才 2.3 KB，完全够用。

集中文件超 `layout/size-cap` 阈值 → 报「建议转资源目录」。
⛔ **转换不自动执行**——它是内容迁移，需用户触发。

## 三类阈值的分工（⛔ 不是同一件事）

| 阈值 | 归属 | 作用 |
|---|---|---|
| 各 skill 的文档拆分规则 | requirements / system-design / verify | 只规定**怎么拆**（按本文「拆分形态」），不再自带大小阈值 |
| sync 归档的 400/500/400/300 行 + 数量 + 状态 | `sync/references/archive.md` | **归档触发器**（行数或数量任一超过即触发检查；状态条件决定哪些条目可归档）|
| 体积分档（`layout/size-cap` 报拦截线以上，警告区间由 keel K4 报） | `shared/scripts/keellib/gates.py` 的 `SIZE_TARGET` / `SIZE_WARN` / `SIZE_BLOCK` | **体积警报**（纯尺寸，无语义条件）|

sync 归档已于 2026-09-23 首次真实执行验证（一个实战项目，净减 767 行），
⛔ 不再是未验证路径。首跑暴露的 8 条规格缺口（拆分布局、任务多对多挂 F、无完成日期等）
已于 2026-11-17 补进 `sync/references/archive.md`，但补后的规格**尚未再次真跑**，
且需求 / 设计 / 测试三类的归档路径从未用真实数据验证 ⇒ 仍 ⛔ 不是按钮式自动出口。
详见 [docs/audits/2026-09-23-sync-archive-first-run.md](../../docs/audits/2026-09-23-sync-archive-first-run.md)。
