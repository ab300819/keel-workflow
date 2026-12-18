# 运行与验收

从[握手](../../shared/constraints.md#最小握手协议)取 `workspace_context`，缺省 inline。逐个 `code_roots` 运行或检查。验收时列出仓库根下 docs/ 外且不属于任何代码根的已跟踪文件，交用户判断。

## 运行测试

读 `03-test-cases*.md` 和分册，提取编号与验收标准（AC）映射。依次查 package.json 测试脚本和依赖、pyproject.toml / setup.cfg / pytest.ini、go.mod、Makefile / Cargo.toml 等，无法确定框架和命令先问用户。依次按文档路径、用例名与描述、框架惯例定位测试。

- 默认全量，按单元（UT）→ 集成（IT）→ 端到端（E2E）执行。可只跑指定层，或经追溯矩阵取指定目标 F 下所有 AC 关联的测试，按目标报告。
- 受影响测试可限层。以指定基线或自动检测的 merge-base 执行 `git diff --name-only <base>`，合并 03 引用变更文件的用例与从 `04-dev-tasks.md` 关联文件反查的任务测试。独立调用时基线不明或无匹配则建议全量。
- [开发后置测试](../../dev-workflow/SKILL.md#全量测试验证约束)由开发直接执行，不派 QA。单任务完成后必跑受影响测试，基线不明或无匹配回退全量加追溯，批量完成后建议全量加追溯。追溯可增量，缺口记 `trace_pending`，不阻塞提交。测试本身仍须通过且 skipped/todo 为零，失败不回滚已提交任务。显式登记暂缓后仍须补跑。
- 每套默认超时 5 分钟，可配置。单项失败继续收集，UT 全失败时独立调用问是否继续后两层，受托或开发自跑继续。

逐层写 `<workspace_context.docs_dir>/devdocs/05-test-report.md`，按根分组核对条目数与框架输出一致。列命令、时间、通过/失败/跳过、通过率、可用覆盖率和建议。首个失败作格式示例，每个失败均列文件、行号、AC、错误和建议。受影响模式补基线、变更文件、匹配测试和未覆盖变更。示例见[报告模板](../templates/test-report-template.md)。

要求追溯时全量运行，按文件和用例名匹配编号，按[义务按档计算](../../shared/constraints.md#义务按档计算)逐 AC 列描述、关联测试、测试与覆盖状态。无关联标未覆盖，关联测试须全部通过，单列无通过测试项。文档用例未找到警告，孤立测试仅提示。带档 AC 和存量 CON 不计，显式引用的测试照跑。只报告，更新交 sync。

摘要给通过率、覆盖率、失败详情和追溯结果。`summary.details` 返回 `tests_run`（unit/integration/e2e 各 passed/failed/total）、`coverage`、`trace_verified`，可接实现验收。

## 实现验收

按任务或目标分批，默认每批完成以下三项，可按请求聚焦。开发前置验证依[审查档位](../../shared/constraints.md#review_profile-四档)执行，不替代独立审查。记录[外审状态](../../shared/constraints.md#独立审查状态机枚举canonical-值域跨-skill-协议)和后续路由，不降级放行。仅警告时可进入独立审查，未解决的阻塞修复或补审后重验，熔断交用户裁定。

### B1 验收标准

遍历 01 含分册，带档 AC 按[质量地板第 4 条](../../shared/constraints.md#质量地板5-条所有档恒定-inline不可协商)核对任务证据与制品。行为型 AC 按[B3](#b3-追溯完整性) 取证，逐条按语义判满足、部分满足或未满足。最新 05 仅辅助，重点查失败项。存在 `00-baseline.md` 时标 `coverage_scope: post-baseline` 并附 `adoption_commit`，只计此后变更，否则标 `coverage_scope: full`。

### B2 设计符合度

对照 02 原文。接口参数或返回值不符、越出模块职责为阻塞。数据流、组件依赖偏离或架构决策未说明兼容和桥接的场景假设（是否发布、内部或公开接口等）为警告。设计需更新交 system-design，阻塞修复后复验。

### B3 追溯完整性

从矩阵变更来源 `<repository>@<sha>` 找历史范围，再查当前代码并实际运行现存测试。分别报告失效提交、已撤销提交、实现删除，不以指针存在或比例判定满足。

独立行为证据指独立测试执行通过、实测截图或落盘的显式豁免（单列理由、范围及实际替代验证方式，延期无效）。核心行为与当前代码矛盾或缺独立行为证据为 P1，非核心行为无法从当前实现、测试与变更形成可复核证据链为 P2。

### 交互实测

在上述检查后执行。按项目配置或 package.json 启动应用，用 Playwright 或 Chrome DevTools MCP 逐条操作并对比 AC，API 可用 curl，结束关闭应用。无浏览器工具说明跳过，仍测可调用 API。启动失败记 P2，保留静态判断。无界面或接口说明未测原因。

`summary.details.impl` 列 `ac_satisfaction`、`design_conformance`、`traceability`、`test_report_used`、`live_verification`。

## UI 对齐

按页面或组件分批，默认两步，按请求可聚焦。

1. 从 01 设计资产 `design_context` 按 `access_method` 取稿（structured_dsl 用 MasterGo getDsl，node_tree 用 Pencil batch_get，vision 读图，manual 请用户描述）。也接受直接提供的 .pen、截图或 Figma。缺工具请用户给设计截图，无稿停下索取。对照 01 逐条查 UI 相关 AC，遗漏为 P1，先补设计稿。
2. 必须用实现截图对照设计稿，默认用户提供，有浏览器工具可自动截。布局层级、关键交互状态（悬停、激活、禁用、错误）不符为 P1，间距、颜色、字体、响应式断点差异按程度判 P2 或 P3。P1 修复后复验。

`summary.details.ui` 返回 `stage1/stage2: pass | fail | skipped`。
