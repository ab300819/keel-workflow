# 系统设计与任务回扫

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 当前 spec_version

- 设计（02）**`design.v4`**（骨架由 `keel doc new` 建，章节合并为现状、方案、接口、数据、影响面、AC 落点、设计审查）
- 拆任务（04）**`tasks.v3`**（卡存成记录，04 整份由工具生成，文件里没有版本号）

## 旧版

卡从 md 变成记录，不由回扫补；02 是旧章节的，也随同一次迁移处理：停下，告诉用户项目要先迁移，经同意后执行 `keel migrate`。

## 补差距

由 pipeline 在握手 `task` 指明回扫设计或回扫任务。先列差距清单，用户确认后才写，复扫无差距不再写。

| 阶段 | 查什么 | 边界 |
|---|---|---|
| 设计 | `doc check` 报的空章节；行为型 AC 缺落点；「设计审查」缺原则校验表 | 不重做分层设计，不改已有决策记录。要重新审查走增量设计 |
| 拆任务 | UI 卡没有 `design_ref` 而 01 有设计资产 | 按[补设计稿引用](task-breakdown.md#补设计稿引用)做；不增删卡、不改状态。补测试或开发审查证据交 dev-workflow |

没有任务卡、没有用例看 `keel trace`，按正常流程补，不算回扫。

返回 yaml-summary-v1，`details` 为 `{from_spec, to_spec, scope}`，拆任务另列 `tasks_affected`。
