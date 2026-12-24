# 追溯健康度评分规则（Health Scoring）

## 评分项

分子分母都取自工具，⛔ 不自己数。「缺口数」是 `.keel/bin/keel trace` 对应那一行的编号个数（写「全部 N 条」的就是 N），没有那一行就是 0；总数取自 `.keel/bin/keel list <类型> --json`。

| 项 | 权重 | 缺口数 | 总数 |
|---|---|---|---|
| 用例覆盖 | 0.30 | 没有用例 | 行为型 AC（`list ac` 里 `tier` 为空的，见[义务按档计算](../../shared/constraints.md#义务按档计算)） |
| 任务卡覆盖 | 0.30 | 没有任务卡 | 全部 AC |
| 条目完整 | 0.20 | 没有 REQ + 没有 AC | 目标 + 需求（`list goal`、`list req`） |
| 实现位置 | 0.15 | 没有填实现位置 | 用例（`list case`） |
| Schema drift | 0.05 | 直接用 `drift_score` | — |

每项得分 = 1 − 缺口数 / 总数；健康度 = 各项得分 × 权重之和，保留两位小数。

- 总数为 0 的项不计，其余项的权重按原比例放大到合计为 1。所有项都不计时不给分，写「没有可评的内容」。
- `drift_score` 取自 `python3 <pipeline_dir>/scripts/health-lint.py --report drift --target <项目根>`，公式见[查询模式](../../pipeline/references/health-lint-implementation.md#查询模式)。为 `null` 或没取得报告时该项不计。
- 健康度只用于呈现，不阻断任何流程。
- `keel trace` 退出码 3（没有进行中的需求）时不评分。

## 不计分但要列出的偏差

| 偏差 | 严重程度 |
|---|---|
| 卡上登记的提交失效（见[追溯核对](trace-mode.md)） | 中 |
| 任务状态落后：代码和测试已完成，卡的状态没改 | 低 |

修复路由见 [SKILL.md § 偏差修复路由](../SKILL.md#偏差修复路由调度器功能)。
