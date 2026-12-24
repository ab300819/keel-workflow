# 日志设计指南

> 日志是调试和问题排查的关键工具，特别是对于手动测试和 E2E 测试场景。
>
> 🔑 **职责边界**：本文是**设计阶段**指南——在设计文档里规划"在哪些操作打日志点"。"怎么写好一条日志"的编码纪律（级别准入、最小上下文、异常纪律、安全红线、事实优先）权威在 [standards 日志规范](../../standards/references/code.md#日志规范)，本文不重复，只在规划日志点时引用。
>

## 安全红线（规划日志点时即须标注）

设计日志点时，对涉及敏感字段（密码 / token / 密钥 / PII / 支付·银行·医疗 / 原始请求响应体 / 原始 SQL 等）的操作必须显式标注"脱敏或不记录"。**完整禁入清单与分级权威见 [standards 日志规范](../../standards/references/code.md#日志规范)**，本文不复制以免漂移。

## 日志级别

级别准入判据（ERROR / WARN / INFO / DEBUG·TRACE）权威见 [standards 日志规范 § 级别准入](../../standards/references/code.md#日志规范)；设计阶段为每个日志点选级别时直接套用，本文不另立标准。

## 关键日志点

设计文档中应列出关键操作的日志点：

```markdown
| 操作 | 日志级别 | 日志内容（仅记安全字段，遵守上方安全红线）| 满足的 AC |
|------|----------|----------|----------|
| 用户登录成功 | INFO | `User login: userId={}` | AC-6 |
| 用户登录失败 | WARN | `Login failed: userId={}, reason={}` | AC-7 |
| 密码验证失败 | WARN | `Password mismatch: userId={}` | AC-7 |
| 数据库异常 | ERROR | `DB error: error_code={}, dependency={}`（禁记原始 SQL/参数）| - |
| 订单创建 | INFO | `Order created: orderId={}, userId={}` | AC-9 |
```

最后一列只留在设计文档里，日志内容和代码 ⛔ 不带 keel 编号，见 [card-flow § 零 keel 编号](../../shared/card-flow.md#零-keel-编号)。

## 日志格式

具体格式（字段集合、JSON / logfmt / 纯文本、字段大小写）由**项目规范**决定，本文不写死——见 [standards 日志规范 § 不写死](../../standards/references/code.md#日志规范)。设计阶段只需保证每个日志点能承载：关联 id、组件、操作、结果，且敏感字段按上方安全红线脱敏或不记录。

## 追溯 ID (Correlation ID)

| 属性 | 说明 |
|------|------|
| **生成时机** | 每个请求入口生成唯一 ID |
| **传递方式** | 通过 Context/Header 贯穿整个调用链 |
| **命名约定** | `traceId` 或 `correlationId` |
| **格式** | UUID 或 `req-{timestamp}-{random}` |

**用途**：
- E2E 测试失败时，通过 `traceId` 查询完整日志链
- 分布式系统中跨服务追踪
- 问题排查时关联所有相关日志

## E2E 测试日志策略

| 场景 | 日志策略 | 说明 |
|------|----------|------|
| 测试通过 | 仅保留 ERROR/WARN | 减少日志量 |
| 测试失败 | 保留完整日志（含 DEBUG） | 便于排查 |
| 手动复现 | 启用 DEBUG 级别 | 最大化信息 |

**失败分析流程**：
```
1. 获取失败测试的 traceId
   │
   ▼
2. 查询该 traceId 的完整日志链
   │
   ▼
3. 定位首个 ERROR/异常点
   │
   ▼
4. 分析上下文日志
```
