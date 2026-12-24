# MTE 正反例代码

规则与阈值以[代码规范](code.md)为准，这里只留容易写错的几类。

## 依赖注入

```typescript
// ❌ 硬编码依赖，测不了
class UserService {
  private db = new Database();
}

// ✅ 从外面传入
class UserService {
  constructor(private users: UserRepository) {}
}
```

## 业务逻辑与 IO 分离

```typescript
// ❌ 折扣规则夹在读写之间，要连库才能测
async function processOrder(id: string) {
  const order = await db.findOrder(id);
  if (order.total > 1000) order.discount = 0.1;
  await db.save(order);
}

// ✅ 规则是纯函数，外层只管读写
function applyDiscount(order: Order): Order {
  return order.total > 1000 ? { ...order, discount: 0.1 } : order;
}

async function processOrder(id: string) {
  await db.save(applyDiscount(await db.findOrder(id)));
}
```

## 避免过度设计

```typescript
// ❌ 只有一种创建方式也上工厂；配置里留着从没用过的开关
class UserFactory { createAdmin() {} createMember() {} }
const config = { maxRetries: 3, enableMetrics: false };

// ✅ 只写现在用得到的
function createUser(role: 'admin' | 'member') {
  return { role, permissions: getPermissions(role) };
}
```
