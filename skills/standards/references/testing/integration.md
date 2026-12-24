# 集成测试

规则与阈值以[测试规范](../testing.md)为准。集成测试验证模块之间的协作，单个模块的逻辑留给单元测试。

| 关注点 | 验证内容 |
|--------|----------|
| 数据流 | 数据在模块间传递正确 |
| 接口契约 | 调用参数、返回值、状态码符合约定 |
| 错误传播 | 下游失败时，上游得到约定的错误 |
| 事务边界 | 提交与回滚正确 |

## 边界

模块之间真实调用，只替换系统外的服务，并核对发出去的请求：

```typescript
test('processPayment 应该抛出 PaymentFailed 当网关返回 500', async () => {
  const gateway = nock('https://api.payment.com')
    .post('/charge', { amount: 1000, currency: 'USD' })
    .reply(500);

  await expect(service.processPayment({ amount: 1000, currency: 'USD' }))
    .rejects.toThrow('Payment failed');
  expect(gateway.isDone()).toBe(true);
});
```

对外 API 至少测成功、输入无效、冲突或无权限三类响应，状态码和响应体都断言。

## 测试数据库

| 策略 | 注意 |
|------|------|
| 与生产同款的容器 | 首选，启动较慢 |
| 事务回滚 | 每个测试结束回滚，自动清理；测不了事务本身 |
| 内存数据库 | 快，但行为可能与生产不一致 |

## 隔离

每个测试自己建数据、自己清理，⛔ 不用上一个测试留下的变量或记录，换个顺序也要能过。
