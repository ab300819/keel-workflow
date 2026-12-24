# retrofit Realign 实例化

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 当前 spec_version

**`baseline.v2`**

适用产物：`docs/devdocs/00-baseline.md`（`retrofit` 基线路径产出）。

版本迁移路径的 `00-retrofit-report.md` 是一次性报告，不回扫。

## Migration Matrix

### v1 → v2

| 分级 | 变更项 | 修复动作 | 判据 |
|---|---|---|---|
| additive | 章节标记 | 旧文件移到 `.keel/old-baseline.md`，`doc new baseline` 重建，再从移走的那份把各节原文逐字搬进同名章节，来源标注照搬；没有同名章节的，按内容归到对应章节，原句保留 | `doc check` 报标记缺失 |
| restructuring | 「护栏」一节的 G-N 条目 | 逐条登记成决策，写法见[基线各章写法](../templates/baseline-template.md#4-仍在约束未来改动的护栏)；登记前列出对照表让用户确认 | 正文有 `### G-` 条目 |
| restructuring | 手写在基线里的接管提交 | 从正文和 frontmatter 删掉。`inline` 的就是代码仓的提交，用 `init --adoption <仓名>=<提交>` 登记；其余布局记的是文档仓的提交，不能照登：逐仓核实，查得到建立基线时该仓所在提交的登记它，查不到的在「本基线的局限」写「<仓名> 代码范围未核实」 | 「建立记录」表或 frontmatter 里写着接管提交 |

项目还没有 `records/meta.json` 的，先照 [new-project-retrofit.md § Step 5](new-project-retrofit.md#step-5-落盘) 落工作区声明，再初始化。`--adoption` 只取旧基线里写着、并按上表核实过的提交，⛔ 不取现在的提交：接入之后的开发会被算成存量代码。没有就不带，初始化后再按上表登记或写进局限。

### 台账版本（tasks / backlog）

| 分级 | 变更项 | 修复动作 | 判据 |
|---|---|---|---|
| restructuring | 旧台账 → `records/` 与 `state/` | 不由回扫补，走[版本迁移](version-migration.md)，基线在其中一并补齐 | 没有 `records/meta.json`，而有 01–05、旧 `state/` 或 `backlog.md` |

## Realign 子流程

入口：pipeline 的规范回扫编排调度。

⛔ **基线不得被自动覆盖重生成。** realign 只做**结构性**查漏补缺（见上面的 Matrix），**不得改写任何带 `用户确认` / `已有文档` / `推导待确认` 标注的正文内容**——那些是问人和挖证据得来的，重生成产不出来。

`codebase-insight.md` 可被扫描重建，基线不可。把基线当可重生成产物处理，等于把它降级成前者的副本。
