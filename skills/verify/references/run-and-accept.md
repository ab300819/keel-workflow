# 运行与验收

从[握手](../../shared/constraints.md#最小握手协议)取 `workspace_context`，缺省 inline。逐个 `code_roots` 运行或检查。验收时列出仓库根下 docs/ 外且不属于任何代码根的已跟踪文件，交用户判断。

## 运行测试

用 `.keel/bin/keel list case --json` 读用例与验收标准（AC）的对应，`impl` 是测试的实现位置，执行命令见 03「测试环境」。依次查 package.json 测试脚本和依赖、pyproject.toml / setup.cfg / pytest.ini、go.mod、Makefile / Cargo.toml 等，无法确定框架和命令先问用户。`impl` 为空的，按用例描述和框架惯例定位，找到后用 `.keel/bin/keel set TC-N` 填上；受托且不在需求分支上时交回派你的会话填。

- 默认全量，按单元 → 集成 → 端到端执行。可只跑指定层，或取指定目标 F 下所有 AC 的用例（`list case --acs AC-N`），按目标报告。
- 受影响测试可限层。以指定基线或自动检测的 merge-base 执行 `git diff --name-only <base>`，合并 `impl` 在变更文件里的用例，与 `files` 含变更文件的卡所引用 AC 的用例。独立调用时基线不明或无匹配则建议全量。
- 开发后置测试由开发直接执行，不派 QA。单任务完成后必跑受影响测试，基线不明或无匹配回退全量加追溯，批量完成后全量加追溯。追溯可增量，缺口不阻塞提交。测试本身仍须通过且 skipped/todo 为零，失败不回滚已提交任务。显式登记暂缓后仍须补跑。
- 每套默认超时 5 分钟，可配置。单项失败继续收集，单元测试全失败时独立调用问是否继续后两层，受托或开发自跑继续。

逐层写测试报告（`05-test-report.md`，建法见[验收报告](../SKILL.md#验收报告)），按根分组核对条目数与框架输出一致。列命令、时间、通过/失败/跳过、通过率、可用覆盖率和建议。每个失败均列文件、行号、AC、错误和建议。受影响模式补基线、变更文件、匹配测试和未覆盖变更。

要求追溯时全量运行。有没有用例看 `.keel/bin/keel trace`；在此之上逐条[行为型 AC](../../shared/constraints.md#义务按档计算) 列关联测试是否全部通过，单列没有通过测试的。`impl` 指向的测试找不到时警告，没有用例对应的测试仅提示。带档 AC 不计，但它显式关联的用例照跑。

摘要给通过率、覆盖率、失败详情和追溯结果。`summary.details` 返回 `tests_run`（unit/integration/e2e 各 passed/failed/total）、`coverage`、`trace_verified`，可接实现验收。

## 实现验收

按任务或目标分批，默认每批完成以下三项，可按请求聚焦。开发前置验证依[审查档位](../../shared/constraints.md#review_profile-四档)执行，不替代独立审查。记录[外审状态](../../shared/constraints.md#独立审查状态机枚举canonical-值域跨-skill-协议)和后续路由，不降级放行。仅警告时可进入独立审查，未解决的阻塞修复或补审后重验，熔断交用户裁定。

### B1 验收标准

只引用 BUG 的卡按[缺陷卡的验收依据](../../bugfix/SKILL.md#缺陷记录)核对，不走下面的 AC。

用 `.keel/bin/keel list ac --json` 遍历，带档 AC 按[质量地板第 4 条](../../shared/constraints.md#质量地板5-条所有档恒定-inline不可协商)核对任务证据与制品。行为型 AC 按[B3](#b3-追溯完整性) 取证，逐条按语义判满足、部分满足或未满足。最新 05 仅辅助，重点查失败项。按[接管提交](../../shared/devdocs-layout.md#编号与项目状态)标 `coverage_scope`；有接管提交的仓只计此后的变更。

### B2 设计符合度

对照 02 原文；没有 02 的轻量卡对照卡里的[简短契约](consistency.md#轻量模式)；只引用 BUG 的卡对照卡里的复现条件与预期，以及缺陷记录的 `root_cause`：改动要落在根因上。接口参数或返回值不符、越出模块职责为阻塞。数据流、组件依赖偏离或架构决策未说明兼容和桥接的场景假设（是否发布、内部或公开接口等）为警告。阻塞修复后复验。

### B3 追溯完整性

从引用该 AC 的卡（`.keel/bin/keel list task --refs AC-N`，再 `task get`）登记的 `commits` 找历史范围；只引用 BUG 的卡直接看它自己的 `commits`，测试看缺陷记录的 `regression`。然后查当前代码并实际运行现存测试。分别报告失效提交、已撤销提交、实现删除，不以指针存在或比例判定满足：提交只说明变化当时发生在哪，不说明今天由哪里实现。

独立行为证据指独立测试执行通过、实测截图或落盘的显式豁免（单列理由、范围及实际替代验证方式，延期无效）。核心行为与当前代码矛盾或缺独立行为证据为 P1，非核心行为无法从当前实现、测试与变更形成可复核证据链为 P2。

### 交互实测

已选交互实测时，在上述检查后执行。按项目配置或 package.json 启动应用，用 Playwright 或 Chrome DevTools MCP 逐条操作并对比 AC，API 可用 curl，结束关闭应用。无浏览器工具说明跳过，仍测可调用 API。启动失败记 P2，保留静态判断。无界面或接口说明未测原因。

### 修复去向

- 代码要改（AC 未满足、代码与设计不符）：引用这条 AC 的卡已完成的，由派你的会话开修复卡（写法同[组审查的修复卡](../../dev-workflow/references/verification-flow.md#收敛)）或登记缺陷，把新卡交 dev-workflow。⛔ 不把已完成的卡号交回去，它不会重做。
- 设计偏离：代码对就交 system-design 改设计，代码错按上一条。
- 缺独立行为证据：先回用例设计补用例，再交 dev-workflow 写测试；或由用户显式豁免。只引用 BUG 的卡不建用例，按[组审查的修复卡](../../dev-workflow/references/verification-flow.md#收敛)开卡补回归测试，再更新缺陷记录的 `regression`。

`summary.details.impl` 列 `ac_satisfaction`、`design_conformance`、`traceability`、`test_report_used`、`live_verification`。

## UI 对齐

按页面或组件分批，默认两步，按请求可聚焦。

1. 从 01 设计资产 `design_context` 按 `access_method` 取稿（structured_dsl 用 MasterGo getDsl，node_tree 用 Pencil batch_get，vision 读图，manual 请用户描述）。也接受直接提供的 .pen、截图或 Figma。缺工具请用户给设计截图，无稿停下索取。对照 01 逐条查 UI 相关 AC，遗漏为 P1，先补设计稿。
2. 必须用实现截图对照设计稿，默认用户提供，有浏览器工具可自动截。布局层级、关键交互状态（悬停、激活、禁用、错误）不符为 P1，间距、颜色、字体、响应式断点差异按程度判 P2 或 P3。P1 修复后复验。

修复去向：设计稿缺状态或缺 AC 描述的行为，请用户找设计补稿；实现与设计稿不符，代码按[实现验收的修复去向](#修复去向)改。

`summary.details.ui` 返回 `stage1/stage2: pass | fail | skipped`。
