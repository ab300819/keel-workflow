# 拆任务细则

命令均为 `.keel/bin/keel …`。

## 前置

按顺序具备，缺哪步停在哪步：

1. 已在[需求分支](../../shared/constraints.md#需求随分支走)上，即 `req start` 跑过；否则写任务卡会被拒。未迁移的旧项目同样会被拒，交 pipeline 调度迁移。
2. 01 的目标、REQ、AC 已写入，02 已写，行为型 AC 已有用例；用例缺了交 verify（用例设计）。bugfix 委托拆存量代码缺陷的不看这一条，按缺陷记录和已证实的根因拆，`refs` 写缺陷编号。
3. 读 `list ac --json`、`list case --json` 和 02；已有卡时加 `list task --json`，避免重复。

## 粒度与依赖

按目标（F）分批，一批拆完一个目标。每个 F 依赖最前的那张卡打通一条最薄的端到端路径（入口到存储或输出），其余卡在它之上加宽；F 没有端到端路径（纯库、纯配置）时不适用，在该卡描述里注明。把模块映射到能独立验收的任务，列具体文件、方法或接口。纯重构优先按文件或模块合卡，避免同文件多次串行变基和重复验证。前置任务写进 `depends_on`，不能成环，写完用 `task list --cycles` 查。

## 分层与步骤

`layer` 填下表的层级名。它只提供风险信号，不决定卡的分组和先后（先后按上文的端到端路径与依赖），执行强度由 [review_profile](../../shared/constraints.md#review_profile-四档) 决定。

| 层级 | 步骤参考 | 常见提议 |
|---|---|---|
| ⚪ 基础设施 | 没有可测行为时，按测试方法在改动前后各验证一次 | 非运行时非安全配置 fast，数据库结构迁移或部署 audit |
| 🔴 核心逻辑 | 测试失败 → 实现通过 → 重构 | guarded，有高风险信号用 audit |
| 🟡 接口层 | 测试失败 → 实现通过 | guarded |
| 🟢 UI 层 | 测试失败 → 实现通过 → 对照设计稿验证 | fast，跨模块契约 guarded |

逐卡提议初值，说明命中信号及是否足以升档，执行时可按实际差异升档。按[流程走向判断](../../shared/constraints.md#流程走向判断)裁定，无确认点且拿不准是否命中 audit 时取 audit。

- **audit** 信号(任一):不可逆数据变更/schema 迁移、安全/认证/权限/密钥、PII/隐私/合规、钱/支付、外部不可逆副作用(邮件/短信/webhook/队列/三方写)、共享核心 API 或被大量模块依赖的模块、复杂算法、线上事故热修、并发/事务、依赖/lockfile/运行时升级、CI/测试框架/质量门自身、生产配置/IaC/部署/特性开关/限流/缓存/重试/幂等/超时、序列化/DTO/协议兼容、高流量热路径、依赖链根节点。
- **guarded** 信号(任一):有分支的新行为、公开/对外接口、跨模块契约、行为边界不清的新测试。
- **move** 信号:任务为拆分/搬移且声明行为不变 → 提议 `move`；执行期判定不过升 `guarded`（见 [constraints.md](../../shared/constraints.md#review_profile-四档) 四档表）。
- **fast**(默认):配置(仅非运行时·非安全·非部署)、文案、样式、有覆盖的内部重构、文档、无下游叶子。

## 写入

一次写一组，通常一个目标一组。同组的卡用 `ref` 起的 `@名字` 互相依赖，文字里提到同组的卡也写 `@名字`；编号由工具分配，按顺序每行输出一个。有一条不合格就整组不写，按提示改完重跑。字段与取值看 `schema task`。

```bash
.keel/bin/keel task add <<'EOF'
[
  {"ref": "@rule", "title": "续借条件与续借时长", "refs": ["AC-1", "AC-3"], "layer": "核心逻辑", "review_profile": "guarded",
   "description": "RenewPolicy.check() 判断续借条件，renewDueDate() 按读者类型算新日期；经续借接口打通到存储",
   "files": ["src/renewal/policy.ts", "src/api/renewals.ts"],
   "steps": ["写 AC-1、AC-3 的用例，确认失败", "实现 RenewPolicy 和 POST /renewals，用例通过", "整理重复的日期计算"],
   "review_focus": "规则表每一行都有对应分支；拒绝时说明是哪一条"},
  {"title": "续借中途失败时保持原日期", "refs": ["AC-2"], "layer": "核心逻辑", "review_profile": "audit", "depends_on": ["@rule"],
   "description": "RenewalService.renew() 把改日期和记次数放进同一个事务，失败整体回滚",
   "files": ["src/renewal/service.ts"],
   "steps": ["写 AC-2 的用例：保存时注入错误，确认失败", "实现事务，用例通过"],
   "review_focus": "事务边界；重试时不重复计次"},
  {"title": "在借清单里的续借按钮", "refs": ["AC-1"], "layer": "UI 层", "depends_on": ["@rule"],
   "description": "LoanList 每行加续借按钮，成功后就地显示新日期；按钮用组件库的 Button",
   "files": ["src/pages/LoanList.tsx"], "design_ref": "图书馆移动端稿：在借清单",
   "steps": ["写 AC-1 的端到端用例，确认失败", "实现按钮和提示，用例通过", "对照设计稿截图"]}
]
EOF
```

- `refs` 写这张卡满足的 AC；跨 F 的工作拆成多张卡。卡不写 F、REQ 和用例编号，它们由 AC 推出，用例看 `list case --acs AC-N`。
- `description` 写做什么，点名方法或接口；`files` 到文件名。AC、测试覆盖率和编码规范不抄进卡里，别处已有。
- `test_notes` 只在用例说不清怎么验时写。没有可测行为的卡（配置、资源、元数据等，通常只引用[带档 AC](../../shared/constraints.md#义务按档计算)）在开头写「无可测行为：<原因>」，再写可复核的通过与失败判据；有用户可观察的行为或拿不准时，按有可测行为处理。
- `review_focus` 只写这张卡特有的审查要点。
- 01 有[设计资产](../../requirements/references/design-context.md)时，UI 卡的 `design_ref` 写「<设计稿名称>：<页面或组件>」，名称照抄设计资产里的 `name`，要用的组件库组件写进 `description`。接口卡推荐写驱动它的页面，其他层不适用。没有设计资产就不写，不阻塞。

写完跑 `trace`，「没有任务卡」的 AC 现在就补。04 整份由工具生成，太长时自动按 F 分页，⛔ 不手改、不手工建分册。

## 增量更新

- 新工作加新卡，编号接着往后排，不重排已有编号。
- 没开始的卡改内容用 `set T-N`，标准输入只给要改的字段；改依赖、档位、层级用 `task set T-N --depends … --profile … --layer …`。不做了用 `task set T-N --status 已取消 --cancel-reason "<原因>"`，卡不能删。
- 已完成的卡不改内容。设计变了要重做，就开新卡，再标记旧卡失效，见[取代旧决策](adr.md#取代旧决策)。

## 补设计稿引用

01 的设计资产新增或更新后做。用 `list task --json` 找出没有 `design_ref` 的 UI 卡，按它引用的 AC 所属的 REQ，与设计资产里各页面的说明匹配，用 `set T-N` 补 `design_ref`。匹配不上的不填，列给用户，由用户指定。
