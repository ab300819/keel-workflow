# 命名正反例

规则与分级以[代码规范 § 命名规范](code.md#命名规范)为准，这里只给例子。

| 类别 | ✅ | ❌ |
|---|---|---|
| 类 / 接口 | `OrderValidator`、`PaymentGateway` | `OrderManager`、`CommonHelper`、`UserInfo`（空泛后缀） |
| 方法 | `sendInvoice(order)`、`user.permissions` | `getUser()` 里写缓存、发埋点（误导名，Blocker）；`fetchUser` / `getOrder` / `retrieveInvoice` 并存 |
| 变量 | 短循环里的 `i`；`overdueInvoices`；导出的 `DEFAULT_RETRY_BACKOFF_MS` | `data = await fetchOrders()`（泛化名，Blocker）；`ordIdx`、`usrMgr`；80 行函数里的单字母 |
| 布尔 | `isEmpty`、`canEdit` | `isNotReady`；`isValid(): ValidationResult`（返回非布尔，Blocker） |
| 常量 | `MAX_RETRIES = 5` | `FIVE = 5`、`if (attempts > 5)` |
| 大小写 | 项目用 camelCase 就写 camelCase，即使语言默认是 snake_case | 同目录 `getUserById` 与 `get_order_by_id` 并存 |

**同概念漂移**：引入新名词前先查项目里已有的叫法，例如 `grep -rn "customer\|account" src/`，已有 `account` 就沿用，⛔ 不再起 `customer`。

**命名空间豁免**：Go 的 `http.Client`、Swift 的 `Order.Status` 由包或类型提供上下文，一个词就够；TypeScript 顶层导出没有这层上下文，写 `ApiClient` 而不是 `Client`。
