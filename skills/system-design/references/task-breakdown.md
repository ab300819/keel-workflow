# 拆任务细则

## 粒度与依赖

按目标（F）分批，一批拆完一个目标。每个 F 依赖最前的那张卡打通一条最薄的端到端路径（入口到存储或输出），其余卡在它之上加宽；F 没有端到端路径（纯库、纯配置）时不适用，在该卡描述里注明。把模块映射到能独立验收的任务，列具体文件、方法或接口。纯重构优先按文件或模块合卡，避免同文件多次串行变基和重复验证。标优先级 P0（阻塞）、P1（重要）、P2（次要），明确前置任务编号，按依赖排序并画无环图。

## 分层与步骤

按下表顺序分组，每张卡属性表填 `TDD 模式`（测试先行方式）。参照[任务模板](../templates/task-template.md)各层示例写步骤。层级只提供风险信号，执行强度由 [review_profile](../../shared/constraints.md#review_profile-四档) 决定。

| 层级 | 步骤参考 | 常见提议 |
|---|---|---|
| ⚪ 基础设施 | 不适用时按测试方法在改动前后各验证一次，开发时登记免测理由 | 非运行时非安全配置 fast，数据库结构迁移或部署 audit |
| 🔴 核心逻辑 | 测试失败 → 实现通过 → 重构 | guarded，有高风险信号用 audit |
| 🟡 接口层 | 推荐测试失败 → 实现通过 | guarded |
| 🟢 UI 层 | 测试失败 → 实现通过 → 对照设计稿验证 | fast，跨模块契约 guarded |

逐卡提议初值，说明命中信号及是否足以升档，执行时可按实际差异升档。按[流程走向判断](../../shared/constraints.md#流程走向判断-新增)裁定，无确认点且拿不准是否命中 audit 时取 audit。

- **audit** 信号(任一):不可逆数据变更/schema 迁移、安全/认证/权限/密钥、PII/隐私/合规、钱/支付、外部不可逆副作用(邮件/短信/webhook/队列/三方写)、共享核心 API 或被大量模块依赖的模块、复杂算法、线上事故热修、并发/事务、依赖/lockfile/运行时升级、CI/测试框架/质量门自身、生产配置/IaC/部署/特性开关/限流/缓存/重试/幂等/超时、序列化/DTO/协议兼容、高流量热路径、依赖链根节点。
- **guarded** 信号(任一):有分支的新行为、公开/对外接口、跨模块契约、行为边界不清的新测试。
- **move** 信号:任务为拆分/搬移且声明行为不变 → 提议 `move`；执行期判定不过升 `guarded`（见 [constraints.md](../../shared/constraints.md#review_profile-四档) 四档表）。
- **fast**(默认):配置(仅非运行时·非安全·非部署)、文案、样式、有覆盖的内部重构、文档、无下游叶子。

## 追溯与设计稿

- 每卡最多关联一个 F（加其 AC），或只关联存量约束 CON；跨 F 的工作拆成多张卡。编码任务必须引用 03 已定义的 UT / IT / E2E 测试编号。测试断言依据 AC，不从实现反推。除不适用外，TDD 执行步骤也要写 AC 和测试编号。
- 无可测业务逻辑的配置、资源、元数据等任务只关联[制品型条件](../../shared/constraints.md#义务按档计算)（可执行或人工）或存量 CON，标 `TDD 模式 = ⚪ 不适用`，可免测试编号，测试方法仍须给出可复核的通过和失败判据。不得间接挂靠其他需求。有用户可观察行为或无法判定时用行为型 F + AC。
- 01 有[设计资产](../../requirements/references/design-context.md)时，UI 卡用 `design_ref` 标明页面或组件（如 D-01 登录页），在 UI 约束列出组件库组件。接口卡推荐标驱动接口的页面，其他层不适用。无设计资产时留空，不阻塞。

## 写入与增量更新

- 主册保留概览、依赖图、执行检查清单和汇总全部任务的唯一生成区。任务过多难以浏览或涉及多个独立模块时提议分册并说明依据，可用 `04-dev-tasks-infra.md`（含非编码任务）、`04-dev-tasks-core.md`、`04-dev-tasks-api.md`、`04-dev-tasks-test.md`。
- 新项目没有 `docs/devdocs/state/` 且没有 `tasks.v2` 或 `backlog.v2` 文档时，先按模板写出带生成区标记的主册，再执行一次 `.keel/bin/keel init`，询问是否安装 git pre-commit hook（见[台账迁移步骤 4](../../pipeline/references/realign.md#台账迁移)）。缺台账且有 v2 文档时不得初始化，交 pipeline 调度迁移。工具未就绪或被拦见[keel 工具](../../shared/constraints.md#keel-工具)。
- 每张新任务按已确定的档位填写 `--profile`，先执行 `.keel/bin/keel task add --title "<标题>" --source dev-tasks --batch <F 编号> [--depends <编号,…>] [--profile <档>] [--milestone M-XXX] [--layer <层>]`，用它输出的编号写定义块。`--batch` 是审查组：有 F 填该 F，无 F 不传（缺省为本卡编号），见 [dev-workflow § 审查组](../../dev-workflow/SKILL.md#审查组)。不扫描最大值，不重排已有编号。状态、依赖、审查档位均不写入定义块属性表。
- 新功能和已确认的改进建议追加到末尾，高优先级修复插入合适位置。变更依赖用 `.keel/bin/keel task set <id> --depends <编号,…>`，同步更新依赖图。已完成任务过多时见[归档规则](../templates/archive-rules.md)。

## 回填设计稿

扫描 04 各册 UI 任务，跳过已有 `design_ref` 的卡。按关联的 REQ、AC 与[设计资产](../../requirements/references/design-context.md)中 `references[]` 的页面和描述匹配，补 D-XX 和可用的 `component_library` 映射。无法匹配则留空并备注「待绑定设计稿」，由用户手动绑定。
