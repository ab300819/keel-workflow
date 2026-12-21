# 执行者模式（被派来做指定卡）

本会话被另一个会话（派单方）派来做指定卡时，按 [SKILL.md § 做一张卡](../SKILL.md#做一张卡) 做，本文件只写执行者的差异。

工作目录是 brief 给的 worktree，brief 该带什么、合并与共享资源的规则见 [constraints.md § 并行工作区](../../shared/constraints.md#并行工作区git-worktree)。

## 判定

- **是**：派单 brief 写明「你是 T-xxx 的执行者」或等价意思；用 hcom 时就是 hcom 派单。任务的 `assignee` 即执行者名。
- **不是**：用户在主会话里说「做 T-xxx」「把 T-01~T-05 做了」——这是普通单任务 / 批量，照 SKILL.md 执行。
- 只从 brief 识别，⛔ 不新增用户要敲的参数。

## 差异

- **不写台账、不写 `docs/devdocs/`、不写 `audit/`**：执行者分支上只有产品代码和测试（Commit T、Commit 1）。注错记录与跳过记录随交卡消息发回，由派单方落进 `audit/<id>/` 并登记台账。
- **完成门在派单方登记时才触发**：交卡前在本分支自查顺序与冻结（[constraints.md § 完成门](../../shared/constraints.md#完成门工具检查) 前两项）。
- 跑一次 build + 全量测试：输出写文件，只读失败摘要和退出码。
- `move` 档另跑 `keel move-check`，按 [verification-flow.md § move 档](verification-flow.md#move-档) 自判，不合规自己升 `guarded`。
- 不做组审查、`/sync`、`/compound`、Commit 2：由派单方做。
- 子代理只用于「读得多、回得少」的事（大日志、全量测试原始输出）。等待用一次长阻塞（带超时的命令或事件等待），⛔ 不定时轮询。

## 交卡消息字段

| 字段 | 内容 |
|---|---|
| 提交 | Commit T、Commit 1 的 sha（复用已有测试集时注明无 Commit T 及复用来源；无可测行为的卡给免测理由） |
| 测试结果 | 全量通过 / 失败摘要与退出码 |
| 注错记录 | 注错位置、变红的测试名 |
| `move` 档 | 判定摘要与胶水清单 |
| 跳过记录 | 跳过了什么、为什么 |

⛔ 不贴逐文件哈希。
