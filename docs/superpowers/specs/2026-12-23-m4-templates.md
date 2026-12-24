# M4 模板附录：记录字段、视图与 md 骨架

> [M4 设计稿](2026-12-23-m4-ledger-and-parallel-design.md)的附录。草案由用户 2026-12-23 认可，之后按设计稿改成最终样子。字段、样张、骨架只写在这里；规则和理由写在设计稿。

## 0. 验收句

> **即使没有大模型，靠工具就能管理除内容外的台账布局、格式和编号。**（用户 2026-12-23）

逐条落成「必须是 keel 命令」的操作。模型只提供内容，命令负责其余：

| 操作 | 现在谁做 | M4 后 |
|---|---|---|
| 分配编号、选前缀 | 模型手写，工具事后扫描 | 写入时工具分配，模型只拿返回值 |
| 引用是否存在（AC 挂 REQ、用例指 AC） | 模型自查，追溯检查事后解析 md | 写入时工具拒绝 |
| 追溯矩阵、条目表 | 模型手写 md 表格 | 工具从 JSON 生成 |
| 新建文件（名字、位置） | 模型按清单自己建 | `keel doc new` / 记录命令建 |
| 超限拆分 | 模型按「拆分形态」手工搬 | 模型只选哪一节，`keel doc split` 搬并改索引 |
| 生成视图分页 | 模型判断是否分册 | 工具按体积自动分页 |
| 收尾清理 | sync 指导模型手工归档 | `keel req close` 整体删除，历史在 git |
| 论述 md 的章节骨架 | 模型照模板抄 | 工具按模板建，`keel doc check` 查必填章节 |

**不兼容**（用户定）：旧项目由一次性 `keel migrate` 转成新格式，工具只认新格式；迁移规则见设计稿 §6.10。

## 1. 前缀登记（一处）

`keellib/ids.py` 是全部前缀的唯一登记处。没有登记的前缀，任何命令都拒绝写入。

共 10 个。判据：有别的记录要靠编号引用它，或者要靠编号更新它的状态；两者都没有就不设前缀。

| 前缀 | 记录 | 编号方式 | 归属 skill | 目录（`docs/devdocs/` 下） |
|---|---|---|---|---|
| F | 目标 | 流水号 | requirements | `state/goals/` |
| M | 里程碑 | 流水号 | requirements | `state/milestones/` |
| REQ | 需求条目 | 流水号 | requirements | `state/reqs/` |
| AC | 验收标准 | 流水号 | requirements | `state/acs/` |
| Q | 待确认 | 流水号 | requirements | `state/questions/` |
| TC | 测试用例，层级看 `level` 字段 | 流水号 | verify | `state/cases/` |
| T | 任务卡 | 流水号 | system-design / dev-workflow | `state/tasks/` |
| BUG | 缺陷 | 日期 + 短名 | bugfix | `records/bugs/` |
| ADR | 架构决策，含护栏 | 日期 + 短名 | system-design / retrofit | `records/adr/` |
| BL | 暂缓项，含外部建议（原洞察） | 日期 + 短名 | backlog / requirements | `records/backlog/` |

`state/` 是需求级，`records/` 是项目级。功能日志没有编号，见 §2.10。

编号规则（全部由工具执行）：

- 流水号由 `state/meta.json` 的计数器分配，不补零，删除后不复用。
- 短名由模型给出，工具校验 `[a-z0-9-]{3,40}`；同一天撞名时，工具在末尾追加 `-2`。
- 日期取写入当天，不接受模型指定。
- 引用规则见设计稿 §6.2。

## 2. JSON 记录样张

所有记录共用的外壳（功能日志例外：没有 `id`，其余相同，同样受 K1 保护）：

```json
{
  "schema": "keel.<类型>.v1",
  "id": "<工具分配>",
  "created_at": "2026-12-23",
  "updated_at": "2026-12-23"
}
```

下面每个样张只列外壳之外的字段。标「内容」的字段由模型提供，其余由工具填写或校验。样张里的 `//` 只是给你看的说明，实际文件是纯 JSON，不带注释。

### 2.1 目标 F（`state/goals/F-1.json`）

```json
{ "schema": "keel.goal.v1", "id": "F-1",
  "title": "用户能用邮箱注册登录",            // 内容，≤80 字
  "why": "新用户目前只能找管理员开户",         // 内容：为什么做、谁受益；可空，视图显示「待补」
  "priority": "P0",                          // P0 / P1 / P2
  "milestone": "M-1",                        // 可空；F → M 唯一权威源
  "origin": "用户反馈" }                      // 内容，自由文本；状态不存，由视图按任务卡算
```

### 2.2 里程碑 M（`state/milestones/M-1.json`）

```json
{ "schema": "keel.milestone.v1", "id": "M-1",
  "goal": "用户能注册登录，并看到自己的清单",    // 内容：一条能走通的使用过程
  "acceptance": "待验证" }                    // 待验证 / 已验证 / 验证中发现问题；只由段末停点写
```

### 2.3 需求条目 REQ（`state/reqs/REQ-1.json`）

```json
{ "schema": "keel.req.v1", "id": "REQ-1",
  "goal": "F-1",                             // 必须存在
  "type": "功能",                             // 功能 / 非功能
  "title": "邮箱注册",                        // 内容，一句话
  "non_goal": null,                          // 内容，可空
  "rules": [                                 // 可空；名字在本 REQ 内唯一
    { "name": "密码要求", "text": "至少 8 位，含字母和数字" },
    { "name": "锁定时长", "columns": ["连续失败", "锁定"], "rows": [["5 次", "10 分钟"], ["10 次", "24 小时"]] } ],

  // 以下只有「功能」有，「非功能」填了会被拒绝
  "actor": "新用户",                          // 必填：人、外部系统、队列或定时器
  "trigger": null, "preconditions": null,    // 可空
  "steps": [                                 // 必填，至少一步；key 由工具分配
    { "key": "s1", "text": "新用户提交邮箱和密码" },
    { "key": "s2", "text": "系统按规则「密码要求」校验并建立账号" } ] }
```

### 2.4 验收标准 AC（`state/acs/AC-1.json`）

功能和非功能共用这一种形状，句子由工具拼。

```json
{ "schema": "keel.ac.v1", "id": "AC-1",
  "req": "REQ-1",                            // 必须存在
  "at": "s2",                                // 可空；功能需求里挂在哪一步
  "condition": "当邮箱已被注册时",              // 内容，可空；以 当 / 在 / 如果 / 若 开头
  "subject": "系统",                          // 内容，必填：谁或什么
  "response": "拒绝注册，并提示「邮箱已存在」",   // 内容，必填：可观察的结果，不带「应」
  "verify": "接口测试：用已注册邮箱再注册一次",   // 内容，必填：怎么验证
  "tier": null,                              // null=行为型；"可执行" / "人工"=制品型
  "manual_reason": null }                    // tier=人工 时必填
```

视图显示为：当邮箱已被注册时，系统应拒绝注册，并提示「邮箱已存在」。

### 2.5 待确认 Q（`state/questions/Q-1.json`）

```json
{ "schema": "keel.question.v1", "id": "Q-1",
  "refs": ["REQ-2"],
  "question": "名额用完时，是排队还是直接拒绝？",  // 内容
  "where": "原文 §3.2 与 §5.1 说法不一",          // 内容，可空：冲突或缺口在哪
  "handling": "暂按较新的 §5.1：直接拒绝",       // 内容，可空：没定之前按哪个写
  "impact": "影响 REQ-2 的主流程和两条 AC",      // 内容
  "owner": "产品",                            // 内容
  "status": "待确认",                          // 待确认 / 已确认 / 不再需要
  "answer": null }                           // 后两种状态必填
```

### 2.6 测试用例 TC（`state/cases/TC-1.json`）

```json
{ "schema": "keel.case.v1", "id": "TC-1",
  "level": "integration",                    // unit / integration / e2e
  "acs": ["AC-1"],                           // 至少一条；跨需求的流程就列多条 REQ 的 AC
  "scenario": "重复邮箱注册",                  // 内容；跨需求流程写有序操作、传递的数据、检查点
  "input": "已存在的 a@b.com",                 // 内容
  "expected": "返回 409 与提示文案",            // 内容
  "priority": "P0",
  "impl": "tests/test_signup.py::test_duplicate_email" }  // 实现位置，可空；代码里不写 keel 编号
```

### 2.7 任务卡 T（`state/tasks/T-1.json`）

现有流程字段保留，改动如下：

```json
{ "refs": ["AC-1"],                          // 取代 source；至少一条，只收 AC / BUG
  "status": "待开发",                         // 新增取值「已取消」，删去「已归档」
  "cancel_reason": null,                     // 已取消 时必填
  "description": "注册接口拒绝重复邮箱",         // 内容，必填
  "files": ["src/signup.py"],                // 以下均为内容，可空
  "steps": [], "test_notes": null, "review_focus": null, "design_ref": null }
```

`superseded_by` 保留，取值改为存在的 T 或 ADR 新编号；`derived_from` 保留。`batch` 由工具算，不再由模型填。

### 2.8 缺陷 BUG（`records/bugs/BUG-2026-12-23-login-timeout.json`）

```json
{ "schema": "keel.bug.v1", "id": "BUG-2026-12-23-login-timeout",
  "title": "登录超时后不跳回登录页",            // 内容
  "found_by": "用户反馈",                     // 内容：手动测试 / 用户反馈 / 自动测试
  "requirement": "feat/signup",              // 发现时所在需求分支，可空
  "severity": "P1",
  "root_cause": "token 过期判断用了本地时钟",    // 内容
  "fix_commits": ["app@3f2a9c1"],            // 由 keel 登记
  "regression": "tests/test_auth.py::test_expired_token_redirect",  // 回归测试位置
  "status": "已修复" }                         // 待修复 / 已修复 / 不修复
```

### 2.9 架构决策 ADR（`records/adr/ADR-2026-12-23-auth-session.json`）

**护栏**的判定只有这一处：`status` 是「已采纳」，且 `constrains` 不为空。已取代、已废弃的 ADR 保留 `constrains` 原文供查，但不再是护栏。

```json
{ "schema": "keel.adr.v1", "id": "ADR-2026-12-23-auth-session",
  "title": "会话改用服务端 session",            // 内容：决定是什么
  "why": "合规要求能随时吊销会话",              // 内容：依据
  "constrains": "不得再把会话状态放进客户端 cookie",  // 内容，可空
  "check": null,                             // 可空：能机械检查时写脚本位置
  "status": "已采纳",                          // 提议 / 已采纳 / 已废弃 / 已取代
  "superseded_by": null,                     // 必须是存在的 ADR
  "body": null }                             // 可空；需要展开论证时由工具建正文（§4.3）
```

### 2.10 功能日志（`records/log/<ledger_commit 前 12 位>.json`，无编号）

由 `keel req close` 或 `keel req abandon` 写，一个需求一份。文件名不用分支名：`feat/a-b` 和 `feat/a/b` 换掉斜杠后会撞名，分支名也可能重复使用。

```json
{ "schema": "keel.log.v1",
  "title": "邮箱注册登录",                      // 取自需求元数据
  "requirement": "feat/signup",
  "result": "已交付",                          // 已交付 / 已放弃
  "summary": "新增注册与登录，会话改服务端",       // 内容；放弃时写原因
  "modules": ["auth", "user"],               // 内容
  "risk": "旧 cookie 会话需要一次性失效",         // 内容，可空
  "closed_at": "2026-12-30",
  "ledger_commit": "3f2a9c1…" }              // 收尾：删除台账前的提交；放弃：被放弃分支的最新提交
```

### 2.11 暂缓项 BL（`records/backlog/BL-2026-12-23-export-csv.json`）

现有 backlog 的字段和状态保留，改动如下：

```json
{ "id": "BL-2026-12-23-export-csv",          // 取代 source_id + entry_no
  "requirement": "feat/signup",              // 登记时所在需求分支，可空
  "origin": null,                            // 内容，可空：外部建议的出处；空表示自己暂缓的事
  "related_ids": [],                         // 只收项目级编号
  "target_id": null }                        // 重新激活时填：需求分支名 / ADR 或 BUG 编号 / patterns/ 下的路径
```

外部建议在用户确认之前不登记；哪些进 BL 见设计稿 §6.4。详情 md 仍是可选的，路径改为 `backlog/<编号>.md`，由工具建，骨架见 §4.6。

### 2.12 元数据（全部由工具写，模型不碰）

`state/meta.json`，一个需求一份：

```json
{ "schema": "keel.requirement.v1",
  "title": "邮箱注册登录",                      // 内容，req start 时给
  "branch": "feat/signup",                   // 只有这个分支能写需求级记录
  "code": { "app": "feat/signup" },          // 代码在别的仓时：仓名 → 分支；同仓为空
  "started_at": "2026-12-23",
  "counters": { "F": 1, "REQ": 2, "AC": 2 } } // 每种前缀已用到的最大号，只增不减
```

`records/meta.json`，一个项目一份：

```json
{ "schema": "keel.project.v1",
  "main_branch": "main",
  "code_main": { "app": "main" },            // 各代码仓的主分支，可空
  "adoption": { "app": "3f2a9c1" },          // 接管时的提交，仓名 → 提交；从基线文档移来
  "migrated_from": null }                    // 迁移前的提交；新项目为空
```

`records/gates.json` 只换位置，内容照旧。

## 3. 生成的 md 视图

规则：工具生成整份文件或文件里的生成区，模型和人都不能改。需求级视图提交进需求分支；项目级汇总不提交，只生成到 `.keel/views/`。分页规则见设计稿 §6.6。

**01-requirements.md 的生成区样张**（论述部分见 §4.1）：

```markdown
<!-- keel:generated begin entries — 由 keel render 生成，勿手改 -->
## 2. 目标清单

| 编号 | 目标 | 为什么做 | 优先级 | 里程碑 | 状态 |
|---|---|---|---|---|---|
| F-1 | 用户能用邮箱注册登录 | 新用户目前只能找管理员开户 | P0 | M-1 | 进行中 |

## 2.5 里程碑

| 里程碑 | 目标 | 验收 |
|---|---|---|
| M-1 | 用户能注册登录，并看到自己的清单 | 待验证 |

## 3. 需求与验收标准

### REQ-1 邮箱注册（功能，F-1）

- **执行者**：新用户
- **不包含**：—

1. 新用户提交邮箱和密码
2. 系统按规则「密码要求」校验并建立账号
   - **AC-1** 当邮箱已被注册时，系统应拒绝注册，并提示「邮箱已存在」。验证：接口测试：用已注册邮箱再注册一次

**规则「密码要求」**：至少 8 位，含字母和数字

### REQ-2 登录接口足够快（非功能，F-1）

- **AC-2** 在 500 并发登录期间，登录接口应在 P95 300 毫秒内返回。验证：`k6 run load/login.js`

## 4. 待确认

无

## 5. 追溯

| F | REQ | AC | 用例 | 任务 |
|---|---|---|---|---|
| F-1 | REQ-1 | AC-1 | TC-1 | T-3 |
| F-1 | REQ-2 | AC-2 | — | — |

未覆盖：AC-2 没有用例、没有任务卡
<!-- keel:generated end entries -->
```

其他需求级视图同理：03 的用例表、整份 04。项目级汇总（缺陷、ADR、暂缓项、功能日志）都是一张表。

## 4. 论述 md 模板

规则（论述型选 A）：

- `keel doc new <类型>` 按模板建骨架，章节标题由工具定。
- 模型只改各章节的正文。
- `keel doc check` 检查什么、哪些拦哪些警告，见设计稿 §6.7。
- 下面只列主要章节；现有模板里仍有消费方的章节作为可选章节保留，范围见设计稿 §6.7。
- 超限时由模型选出要拆的章节，`keel doc split <文件> --section <标题>` 把它搬进清单登记的分册，并在主文件写索引行。

样张里的 `<!-- keel:section 名称 required -->` 标记必填章节，`optional` 标记可删章节。标记行由工具维护。

### 4.1 01-requirements.md 论述部分

```markdown
---
spec_version: req.v5
requirement: feat/signup
---
# 需求：<工具填，取自需求分支的标题>

<!-- keel:section 原始需求 required -->
## 0. 原始需求
<用户原话，或需求文档的要点、关键原句和出处>

<!-- keel:section 背景与目标 required -->
## 1. 背景与目标
<背景、要解决的问题、目标用户>

<!-- keel:generated begin entries -->
（由工具生成，见 §3）
<!-- keel:generated end entries -->

<!-- keel:section 范围边界 required -->
## 7. 范围边界
### 7.1 本次包含
### 7.2 本次不包含

<!-- keel:section 风险与假设 optional -->
## 8. 风险与假设
```

### 4.2 02-system-design.md

```markdown
---
spec_version: design.v4
requirement: feat/signup
---
# 系统设计：<工具填>

<!-- keel:section 现状 required -->
## 1. 现状
<!-- keel:section 方案 required -->
## 2. 方案与关键取舍
<!-- keel:section 接口 optional -->
## 3. 接口契约
<!-- keel:section 数据 optional -->
## 4. 数据模型
<!-- keel:section 影响面 required -->
## 5. 影响面与兼容性
<!-- keel:section 落点 required -->
## 6. AC 落点
<每条行为型 AC 在设计中的位置；带档的 AC 不要求>
```

### 4.3 ADR 正文（`adr/ADR-<日期>-<短名>.md`）

只在需要展开论证时才建。只有一句依据的决定写在 JSON 里就够，不为凑章节编造备选方案。

```markdown
---
id: ADR-2026-12-23-auth-session      # 工具填，与元数据一致
---
# <工具填：取元数据 title>

<!-- keel:section 背景 required -->
## 背景
<!-- keel:section 决策 required -->
## 决策
<!-- keel:section 备选与放弃理由 required -->
## 备选与放弃理由
<!-- keel:section 后果 required -->
## 后果
```

### 4.4 00-baseline.md（基线，留在主分支）

章节沿用现有模板，标题不变，只有「护栏」一节改成指向命令。

```markdown
---
spec_version: baseline.v2
---
# 项目基线：<项目名>

<!-- keel:section 建立记录 required -->
## 1. 建立记录
<!-- keel:section 目的与边界 required -->
## 2. 项目目的与边界
<!-- keel:section 发布状态 optional -->
## 2.1 发布状态与命名约定
<!-- keel:section 硬约束 required -->
## 3. 代码外部的硬约束
<!-- keel:section 护栏 required -->
## 4. 仍在约束未来改动的护栏
见 `keel list adr --guard`
<!-- keel:section 已知未知 required -->
## 5. 已知未知 + 证据冲突
<!-- keel:section 权威来源 required -->
## 6. 权威来源地图
```

### 4.5 报告类

章节和「什么时候必填」都沿用现有模板，工具只管开头、标记和生成区。共用的开头：

```markdown
---
spec_version: <各自常量>
requirement: feat/signup
generated_at: 2026-12-23          # 工具填
---
# <报告名>

<!-- keel:generated begin metrics -->（覆盖率、未覆盖 AC、用例数等，由工具从台账算出）<!-- keel:generated end metrics -->
```

有条件的章节标 `optional`，条件由写报告的 skill 掌握，与现在一样。

| 文件 | 章节（未注明的为必填） |
|---|---|
| `verify-report.md` | 开头另有 `verified_commit`。摘要：验证范围、各维度结论（跳过的写原因）、P1/P2/P3 数量；「要你知道的」（有 P1/P2 时）；A 文档对齐、B 实现正确性、C 界面对齐（各在验证范围包含它时）；问题汇总；修复路由 |
| `readiness-report.md` | 摘要；任务文件路径具体性；设计与任务一致性；里程碑分段可交付（有里程碑时）；问题汇总；修复路由。原 D1、D3 的结果改由生成区给出 |
| `05-test-report.md` | 执行摘要；分层结果；失败详情（有失败时）；追溯验证结果（只做追溯验证时）；覆盖范围（按变更选测时）；建议 |
| `00-progress-report.md` | 偏差汇总；下一步 |
| `05-refactor-audit.md` | 审查范围；发现的问题；建议顺序；预计影响 |
| `05-refactor-plan.md`、`05-refactor-rewrite.md` | 沿用现有 refactor 的章节 |
| `05-refactor-report.md` | 概览；重构前后状态；重构内容；测试报告；风险与注意事项（有时）；下一步（有时） |
| `00-retrofit-report.md`（项目级，无 `requirement`） | 迁移概览；文件变更；编号映射（工具生成）；待完善项；下一步 |

### 4.6 其余

**03-test-cases.md 的论述部分**（用例表和追溯由工具生成）

```markdown
---
spec_version: test.v3
requirement: feat/signup
---
# 测试用例：<工具填>

<!-- keel:section 测试策略 required -->
## 1. 测试策略
<!-- keel:section 覆盖率要求 optional -->
## 2. 覆盖率要求
<!-- keel:generated begin cases -->（用例表）<!-- keel:generated end cases -->
<!-- keel:section 测试环境 required -->
## 3. 测试环境
<框架、执行命令>
```

**patterns/<短名>.md**（项目级）

```markdown
# <短名>                       <!-- 工具填 -->

**日期**：2026-12-23          <!-- 工具填 -->
**类型**：正面模式 / 陷阱 / 决策 / 工作流

<!-- keel:section 来源 required -->
## 来源
<需求分支名或提交，不写需求级编号>
<!-- keel:section 问题背景 required -->
## 问题背景
<!-- keel:section 解决方式 required -->
## 解决方式
<!-- keel:section 适用条件 required -->
## 适用条件
<!-- keel:section 禁忌条件 required -->
## 禁忌条件
<!-- keel:section 补充说明 optional -->
## 补充说明
```

**backlog/BL-<日期>-<短名>.md**（项目级，可选的详情）

```markdown
# <工具填：编号与标题>

<!-- keel:section 背景 required -->
## 背景
<从哪来、为什么现在不做>
<!-- keel:section 重新激活条件 required -->
## 重新激活条件
```

**不套这套骨架的**：`docs/codebase-insight.md` 不在 `docs/devdocs/` 下，标题和顺序已由 retrofit 固定，照旧；02 的分册由 `keel doc split` 搬出，沿用主文件的章节；外审材料（`audit/`）是工具和外部模型的产物，照旧。
