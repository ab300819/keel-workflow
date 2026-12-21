# feature 分步委托

## 完整与深度模式

Step 0 按 [01 编号扫描](../../requirements/references/incremental-mode.md#编号扫描)核对已有需求编号，从 03 提取各类测试最大编号，从已有 02 提取模块、核心接口和数据实体。缺少的文档不推算存量编号。

Step 1–4 每步必须用 Task 委托。每步展示下表摘要，默认等用户确认后继续，不自行跳步。[交互详略](../../shared/constraints.md#最小握手协议)为 fast 时免这四次常规确认，取舍与依据写入功能日志和最终摘要。[必须确认](../../shared/constraints.md#必须确认)的事项照常确认，无岔路不额外问。

| 步骤 | 委托与握手 task | 输入 | 产物与确认摘要 |
|---|---|---|---|
| 1 | requirements（初始或增量） | 功能描述和编号现状 | 01 目标、需求条目、验收标准编号，关键变更和追溯矩阵 |
| 2 | system-design（设计） | 新增编号、架构摘要和影响分析问题 | 02 模块和接口变更、影响范围、兼容性和回归风险 |
| 3 | verify（用例设计） | 新增验收标准和受影响的接口、模块 | 03 新增测试编号和矩阵更新情况 |
| 4 | system-design（拆任务）；深度模式在 task 里写明「非 move 卡审查档不低于 guarded」 | 目标、验收标准、03 已定义的测试编号及受影响的模块、接口 | 04 新增任务范围、[分层与测试先行方式](../../system-design/references/task-breakdown.md#分层与步骤)，按[任务设计原则](../../system-design/templates/task-template.md)核对 |

## 开发就绪

以下步骤适用于所有模式，角色调用均用 Task。

**Step 4.5** 委托 verify，握手 task 写「开发就绪」和本次新增编号范围。核对 [readiness-report.md](../../verify/templates/readiness-report.md) 的放行结论和[问题分级](../../verify/references/p-severity-rubric.md)。

- 有 P1 或未取得通过证据，阻塞开发，展示缺口，修复后重试。
- 通过但有 P2/P3 警告，展示并请用户决定是否继续。
- 全部通过自动进入 Step 5。

**Step 5** 按[功能日志模板](../templates/feature-log-template.md)追加到 `docs/devdocs/00-feature-log.md`，同一次变更的判定表只记一次。

**Step 6** 展示新增任务范围并询问是否继续开发（默认是）。用户选择否时交付任务编号并结束，选择是则委托 dev-workflow 执行该范围，编码遵循 code-quality 和 testing-guide。深度模式的独立审查靠 Step 4 定的审查档：组内有 guarded/audit 卡时，[组审查](../../dev-workflow/SKILL.md#组审查)自带异种模型外审，不另传参数。开发成功后，深度模式再单独委托 verify，task 写「文档对齐」和本次变更范围；握手 `task` 已写明「文档对齐由 pipeline 后置 verify 完成」时跳过这一步。

## 调度原则

- 子代理自行读取所需文档，步骤间只传 [yaml-summary-v1](../../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 摘要和新增编号，不传全文。编排层不读完整产出自行排障。
- 子代理返回 `failed` 时停下，展示 `blockers` 询问用户。未成功不推进。dev-workflow 返回 `partial` 时，feature 也返回 `partial`，原样上传 `summary.details.milestones_pending` 和 `next_recommended`，等待用户验证。
