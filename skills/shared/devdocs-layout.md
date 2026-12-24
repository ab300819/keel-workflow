# devdocs 布局清单

> **本文件是 `docs/devdocs/` 里「允许存在什么」的单一真源。**
> 消费方：`health-lint.py` 与 keel（运行时读清单 JSON）· 各产出 skill（落盘路径权威）。
>
> ⛔ **任何 skill 新增一种 devdocs 产出，必须先在清单 JSON 登记。** 历史教训：`verify-report.md` /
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
| 末尾 `/**` | 该目录下任意层级的任意文件 |
| 其他 | 字面量 |

⛔ 只有生产方明确声明过分册的才填 `parent`；
⛔ 不得靠文件名连字符反推（`05-refactor-audit.md` 反推会去找不存在的 `05-refactor.md`）。

## 编号与项目状态

- **01～04** 依次是需求 `01-requirements.md`、设计 `02-system-design.md`、用例 `03-test-cases.md`、任务 `04-dev-tasks.md`，各含清单登记的分册；名字带 `-F-<N>` 的是工具生成的分页，不手工新建。
- **05 不是一份文件**，是两类互不相干的记录：测试报告 `05-test-report.md`、重构记录 `05-refactor-*.md`。提到 05 时写全文件名。
- **已接入 keel**：有 `records/meta.json`。**有进行中的需求**：有 `state/meta.json`。两者都不看 01～04 在不在。
- **接管提交**：keel 接管已有项目时各代码仓所在的提交，记在 `records/meta.json` 的 `adoption`（仓名 → 提交），由 retrofit 登记后不再变。它之前的存量代码没有需求记录，所以覆盖率和验收只算它之后的变更，报告按下表标明范围，⛔ 不把局部覆盖率说成全系统的：

  | `adoption` | `00-baseline.md` | 报告写 |
  |---|---|---|
  | 有登记 | — | `coverage_scope: post-baseline`，列出各仓的接管提交；没登记到的代码仓写「代码范围未核实」 |
  | 空 | 有 | `coverage_scope: unverified`，写明「代码范围未核实」，建议 retrofit 补登记；基线的局限里已写明的不再建议 |
  | 空 | 没有 | `coverage_scope: full` |

  旧基线正文里手写的提交号不作数，它可能是文档仓的提交。

## 清单

清单在 [devdocs-layout.json](devdocs-layout.json)，数组里一行一条，取第一条匹配行：

| 字段 | 含义 |
|---|---|
| `path` | 相对 `docs/devdocs/` 的路径模式 |
| `owner` | 产出它的 skill（`keel` 为工具） |
| `parent` | 主文件；`null` 表示无主从关系 |
| `lifetime` | 寿命：`需求` 只随需求分支存在，`项目` 长期保留 |

## 拆分形态

主文件只留概览与分册索引，内容只出现在一个文件；超限按清单里该文件的分册行拆，没有分册行先登记。

## 两类阈值的分工（⛔ 不是同一件事）

| 阈值 | 归属 | 作用 |
|---|---|---|
| 各 skill 的文档拆分规则 | requirements / system-design / verify | 只规定**怎么拆**（按本文「拆分形态」），不再自带大小阈值 |
| 体积分档（`layout/size-cap` 报拦截线以上，警告区间由 keel K4 报） | `shared/scripts/keellib/` 里 `layout.py` 的 `SIZE_TARGET`、`gates.py` 的 `SIZE_WARN` / `SIZE_BLOCK` | **体积警报**（纯尺寸，无语义条件）|
