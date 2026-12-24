# 单元测试

规则与阈值以[测试规范](../testing.md)为准。

## 断言

验证具体的值、结构、集合内容或错误类型。`toBeDefined`、`toBeTruthy`、`not.toBeNull`、`typeof` 只能作辅助，不能单独出现；没有断言的测试等于没写。

```typescript
// ❌ expect(result).toBeDefined();
expect(result.total).toBe(150);
expect(result.items).toHaveLength(3);
await expect(service.create(invalid)).rejects.toThrow(ValidationError);
```

## 一个测试只验证一个行为

名称写清预期与条件，结构按 Arrange / Act / Assert：

```typescript
test('calculateDiscount 应该返回 10% 折扣当订单金额超过 1000', () => {
  const order = createTestOrder({ total: 1100 });

  const result = calculateDiscount(order);

  expect(result.discountRate).toBe(0.1);
  expect(result.finalTotal).toBe(990);
});
```

测试数据用工厂函数（`createTestOrder(overrides)`），只写与本测试有关的字段。

## Mock

- 只 Mock 外部依赖：外部 API、数据库、文件系统、网络、第三方服务。⛔ 不 Mock 被测模块的内部实现、纯函数和自己的业务逻辑，否则测的是 Mock。
- Mock 了就要核对调用参数：

```typescript
const fetchUser = jest.fn().mockResolvedValue({ id: 1, name: 'test' });
const result = await loadUser(1, { fetchUser });
expect(fetchUser).toHaveBeenCalledWith(1);
expect(result.name).toBe('test');
```

- 断言外部看得到的结果，⛔ 不断言内部方法被调用（`spyOn(service, '_internal')`）。
