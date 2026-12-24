# 代码分支覆盖分析

AC 测试验证「该做什么」，分支分析补上需求没写、出错却会让系统崩的路径。什么时候做、约束见[测试规范](../testing.md#代码分支覆盖分析)。

## 步骤

1. 列出代码里的分支：

   | 代码 | 要测的路径 |
   |----------|---------------|
   | `if` 无 else、早返回 | 条件成立，以及跳过 |
   | `switch` | 每个 case 与 default |
   | `&&`、`\|\|`、`??`、三元 | 每种短路结果 |
   | `try/catch` | 正常、每类异常、重抛、降级返回 |
   | 循环 | 零次、一次、多次、提前终止 |

2. 对照已有测试，标出没覆盖的。项目有覆盖率工具就用它的分支报告（`--coverage`、`--cov-branch`），不靠读代码猜。
3. 没覆盖的分两类处理：
   - **防御性逻辑**（空值、参数校验、异常转换）→ 直接补测试。
   - **业务规则**（比如不同金额的折扣）→ 说明漏了 AC：先补 AC 和用例，再按用例写测试，⛔ 不照着实现写断言。

```typescript
// saveOrder 抛 DatabaseError 时要转成领域错误：防御性逻辑，直接补
test('processOrder 应该抛出 OrderProcessingError 当数据库错误', async () => {
  saveOrder.mockRejectedValue(new DatabaseError('connection failed'));
  await expect(processOrder(createTestOrder())).rejects.toThrow(OrderProcessingError);
});
```
