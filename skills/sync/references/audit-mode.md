# 追溯健康度检查（audit）

> 在 trace 的缺口之上，补查工具判断不了的几项，并算出健康度。

## 检查项目

| 检查项 | 怎么查 | 健康标准 |
|--------|----------|----------|
| **追溯缺口** | 用 trace 阶段的 `keel trace` 输出，⛔ 不自己数 | 没有缺口 |
| **带档 AC 取证** | 用 `.keel/bin/keel list ac --json` 找 `tier` 非空的 AC，对引用它们的已完成的卡按[质量地板](../../shared/constraints.md)第 4 条核对证据；缺失时列出卡和 AC 编号 | 证据可复核。单列，不计入健康度 |
| **待确认问题** | `.keel/bin/keel list question --status 待确认` | 列出来提醒用户；收尾前必须了结，由 `keel req close` 拦 |

## 报告内容

按上表三项各写一节，没有问题的写「无」。缺口行照抄 `keel trace`，每条给出交给哪个 skill。健康度按[评分规则](health-scoring.md)计算，写明各项的分子分母。
