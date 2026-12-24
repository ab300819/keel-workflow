# 健康回扫

用户要求检查文档健康时，把工具的检查结果汇成一份报告。默认只扫描，不写任何文件；只看当前规范下文档是否健康，不做规范升级，不做目录迁移。

## 扫描

用户限定了路径或规则就只看那部分（`health-lint.py` 的 `--target` 归一到项目根，`--fix <rule_id>` 只筛选、不修复）。依次跑，都只读：

| 查什么 | 命令 | 说明 |
|---|---|---|
| 模板版本 | `python3 <pipeline_dir>/scripts/health-lint.py --report drift --target <项目根>` | 差距交[规范回扫](realign.md) |
| 文件归位、分册登记、体积 | `python3 <pipeline_dir>/scripts/health-lint.py --target <项目根>` | 规则与处置见[规则集](health-lint-implementation.md#rule-集11-条) |
| 引用与格式 | `.keel/bin/keel doc check` | 退出码 1 是有拦截项 |
| 追溯缺口 | `.keel/bin/keel trace` | 退出码 1 是有缺口；3 是没查成，看输出：没有进行中的需求记「不适用」，要迁移的先迁移 |
| 决策与正文是否同改、子模块指针 | 人工审查 | 工具没实现的两条，判据见[规则集](health-lint-implementation.md)；⛔ 不当作通过 |

会话启动时的提示只覆盖文件归位、分册登记、体积三条，命中后来这里跑全量。

## 报告

逐条列：位置、是什么问题、是不是拦截项、交给谁修。交给谁按下表：

| 发现 | 修法 |
|---|---|
| `layout/unknown-path`、`layout/unregistered-split` | 这里修：展示文件名、清单里相近的位置（不超过 3 个）和「移出 devdocs」，由用户选；⛔ 判不出归属时不猜 |
| `layout/size-cap` | 人工：按[拆分形态](../../shared/devdocs-layout.md#拆分形态)拆 |
| `doc check` 的拦截项 | 这里修：按每条自带的处置改正文，换成哪个编号还是删掉引用，由用户确认 |
| 追溯缺口 | 按 [sync 的偏差修复路由](../../sync/SKILL.md#偏差修复路由调度器功能)交对应 skill |
| 模板版本差距 | [规范回扫](realign.md) |
| 人工审查的两条 | 按[规则集](health-lint-implementation.md)的处置 |

## 修复

用户明确要求修复时才做：

1. 工作区要洁净；重跑一遍扫描，以这次结果为准，要用户定的先问完。
2. 只修上表写「这里修」的。移动文件时同批更新指向它的引用。每类改动单独提交，不改写已有的提交。
3. 修完重跑全部扫描核对，⛔ 不用估算的数。出错就停下，用 `git revert` 撤掉这次的提交或继续改，由用户定。

返回 yaml-summary-v1：`details.scope` 为 `health`，写明拦截项与警告各几条、还有几项等用户定；`output_files` 只列实际改动的文件；下一步先规范回扫，再健康修复，都没有就为空。无法提问时，要用户定的项列进待确认，状态 `partial`。
