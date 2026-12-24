# 追溯补充检查（audit）

> 在 trace 的缺口之上，补查工具判断不了的两项。

| 检查项 | 怎么查 | 要求 |
|--------|--------|------|
| **带档 AC 取证** | 用 `.keel/bin/keel list ac --json` 找 `tier` 非空的 AC，对引用它们的已完成的卡按[质量地板](../../shared/constraints.md)第 4 条核对证据；缺失时列出卡和 AC 编号 | 证据可复核 |
| **待确认问题** | `.keel/bin/keel list question --status 待确认` | 列出来提醒用户；收尾前必须了结，由 `keel req close` 拦 |

报告里先照抄 `keel trace` 的缺口行（⛔ 不自己数，不换算成分数），再按上表各写一节，没有问题的写「无」；每条给出交给哪个 skill。
