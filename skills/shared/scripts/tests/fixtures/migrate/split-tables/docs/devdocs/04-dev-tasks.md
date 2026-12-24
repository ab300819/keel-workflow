---
generated_by: ms-dev-tasks
spec_version: tasks.v2
generated_at: 2026-09-07T23:59:00+08:00
---

# 开发任务：合成样例

| 文件 | 内容 |
|---|---|
| [`04-dev-tasks-core.md`](04-dev-tasks-core.md) | 核心分册 |

#### 外审台账

| 任务 | 档 | 已提交？ | `ext_review_state` | 备注 |
|---|---|---|---|---|
| `T-10` | audit | ✅ `abc1234`（rebase 后为 `def5678`）| **`EXT_UNRESOLVED`** | 合成备注 |

## 2. 任务总表

### 2.1 旧口径表

| # | 任务 | 层 | profile | 归属 | 依赖 | 关联需求 | 分册 |
|---|---|---|---|---|---|---|---|
| T-20 ✅ | 旧口径表里的任务 | ⚪ | fast | A | 无 | CON-001 | infra |
| T-21 关闭（2026-11-15） | 关闭的任务 | ⚪ | fast | A | 无 | CON-001 | infra |
| T-22 | 状态在分册的任务 | 🔴 | guarded | B | T-20 | CON-002 | core |
| T-23 🔍 待审查 | 待审查的 guarded 任务 | 🟡 | guarded | C | 无 | CON-003 | api |
| T-24 🔍 待审查 | 待审查的 audit 任务 | 🔴 | audit | C | 无 | CON-003 | core |

### 2.2 当前汇总

| ID | 描述 | 状态 | profile | 执行 | 依赖 | 来源 | 层 |
|---|---|---|---|---|---|---|---|
| T-10 | 外审台账任务 | ✅ | audit | A | 无 | CON-001 | infra |
| T-11 | 等前置的任务 | 进行中 | guarded | B | T-10 | AC-001 | core |
| T-12 | 等审查的任务 | 🔍 待审查 | fast | C | T-11 | — | core |
| T-13 | 分册任务 | 待开发 | fast | A | T-11 | — | core |
| T-12a | 带字母后缀的编号 | 待开发 | fast | A | 无 | — | core |
| T-RF-1 | 重构编号 | 待开发 | fast | A | 无 | — | core |

## 10. 执行检查清单

| 任务 | 阶段 | 层 | review_profile | 归属 | 测试 |
|---|---|---|---|---|---|
| T-20 简称 | ① | ⚪ | fast | A | [ ] |

## 3. 其余正文

人写的正文保留。
