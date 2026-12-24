# E2E 测试

规则以[测试规范](../testing.md)为准。E2E 从用户角度验证能不能完成一个目标，不测内部实现、单个组件的边界和 API 响应细节。

| 优先级 | 场景 | 覆盖要求 |
|--------|----------|----------|
| **P0** | 核心业务流程（注册、登录、支付、核心功能） | 100% |
| **P1** | 重要功能（搜索、筛选、设置） | 按风险选择 |
| **P2** | 辅助功能 | 可选 |

一个测试对应一个用户目标：只查按钮文字太细，从注册一路测到支付太粗。

```typescript
test('新用户应该能够完成注册', async ({ page }) => {
  await page.goto('/register');
  await page.getByLabel('邮箱').fill(`test-${Date.now()}@example.com`);
  await page.getByLabel('密码').fill('SecurePass123');
  await page.getByRole('button', { name: '注册' }).click();

  await expect(page).toHaveURL('/dashboard');
  await expect(page.getByTestId('welcome')).toContainText('欢迎');
});
```

- **等待**：等具体条件（`toBeVisible`、`toHaveText`、`toHaveURL`），⛔ 不用固定延时（`waitForTimeout`）。
- **选择器**：用角色、标签或 `data-testid`，⛔ 不用样式类名和层级结构。
- **数据**：每个测试用唯一数据，自己建、自己清理，不依赖其他测试和执行顺序。
- **页面对象、视觉快照**：项目已经在用才跟着用。
