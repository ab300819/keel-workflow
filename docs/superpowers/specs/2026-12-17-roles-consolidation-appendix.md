# 角色收拢一期附录

## A. 合并前基线

2026-12-17，`refactor/roles` 的 `1fc55ffdde9e3174a37b6d79d9006f50d68210af`。以下路径相对 `skills/`（A.4 命令从仓根执行）。对每个计入文件用 `wc -c` 取整文件字节，含 frontmatter，不换算 token。行号均指该提交。

### A.1 单阶段读入量

按设计稿 §8.2a 单独调用，无特殊分支。合并前与合并后复测采用同一口径：计入该阶段的 SKILL.md 及其流程明确要求读取或依照执行的 reference、template，无论文件位于哪个目录。其他 skill 的 SKILL.md、shared/constraints.md、项目输入和产物均不计。A.2 仍按场景计入实际打开的跨目录规格。设计取初始设计，需求取明确短输入，拆任务和用例设计走标准模式，运行测试取全量，清审有待审任务。

| 阶段 | 入口与流程依据 | 入口字节 | 另计文件与依据（相对所属 skill，跨目录从 skills 根写起） | 合计字节 |
| --- | --- | ---: | --- | ---: |
| 设计 | system-design/SKILL.md:70–108 | 23431 | :93 强制通过边界自查清单 `references/design-boundary-guide.md` 3482；:284 章节编号和标题以 `templates/design-template.md` 16437 为准 | 43350 |
| 拆任务 | dev-tasks/SKILL.md:59–73 | 16954 | :71 参照 `templates/task-template.md` 7929 各层级示例；:198 确认前加载 `references/tar-rubric.md` 1298 自检 | 26181 |
| 用例设计 | test-cases/SKILL.md:102–131 | 15103 | :323 要求确认前加载 `requirements/references/ac-quality-rubric.md` 1251 自检 | 16354 |
| 运行测试 | test-run/SKILL.md:41、68–124 | 10733 | 无 | 10733 |
| 文档对齐 | verify/SKILL.md:84–144 | 29622 | 无 | 29622 |
| 实现验收 | verify/SKILL.md:145–213 | 29622 | 无 | 29622 |
| UI 对齐 | verify/SKILL.md:215–267 | 29622 | 无 | 29622 |
| 开发就绪 | verify/SKILL.md:269–326 | 29622 | 无 | 29622 |
| 清审 | verify/SKILL.md:32、35、404 | 29622 | :32、404 要求按 `dev-workflow/references/verification-flow.md` 29822 的失败矩阵判定并写回 | 59444 |
| 初始需求 | requirements/SKILL.md:71、112 | 22242 | :112 按 `references/design-context.md` 7318 探测设计资产；:130、291 按 `references/ac-quality-rubric.md` 1251 逐目标和确认前检查，同次只读一次 | 30811 |

**存疑（不计入以上合计）**。下表区分必须执行的动作与是否必须打开引用文件。

| 阶段 | 存疑文件 | 理由 |
| --- | --- | --- |
| 设计 | system-design/SKILL.md:90、99、295、342–349 的 `references/{solid-principles-guide,design-review,code-structure-conventions,mte-rubric}.md` | 自查和审查必做，链接给出判据或例子，未明令加载 |
| 用例 | test-cases/SKILL.md:169–175 的 `templates/{test-cases,unit-test,integration-test,e2e-test}-template.md` | 仅列详细模板，正文已有格式，小项目可合册 |
| 用例 | test-cases/SKILL.md:319、331 的 `testing-guide/SKILL.md` | 覆盖率目标须按核心阈值表执行，断言判据以它为权威，但未明确每次都要打开；且为跨 skill 入口 |
| 运行 | test-run/SKILL.md:225 的 `templates/test-report-template.md` | 正文已列报告内容 |
| 文档 | verify/SKILL.md:124 的 `system-design/references/solid-principles-guide.md` | 引用规则出处，正文已给出缺场景说明的 P2 判据 |
| 文档 | verify/SKILL.md:128 的 `pipeline/references/health-lint-implementation.md` | 默认要检查 ADR 与正文同期修订，委托同款算法，未要求另读实现说明 |
| 文档、实现、UI、就绪 | verify/SKILL.md:338 的 `references/p-severity-rubric.md` | 四个维度都要判 P 级，但 :330–336 已列分级表，细则注明“执行时按需加载” |
| 文档、实现、UI、就绪 | verify/SKILL.md:347 的 `templates/{verify-report,readiness-report}.md` | :344–345 已列必填字段，模板补示例 |
| 需求 | requirements/SKILL.md:209、213 的 `templates/requirements-template.md` | 正文列章节，缺 frontmatter 时才明确按模板恢复 |

另有明确的条件分支，不摊入常规调用。例如 system-design/SKILL.md:230 进入增量设计才必须读 `references/incremental-design.md`（10450），requirements/SKILL.md:70、72、83 的探索、大文档、发布清单按输入触发。verify/SKILL.md:385 的 IT 完备性判据按需查。五行 verify 复用同一入口，合并维度的一次调用只加载一份。

### A.2 三个请求的场景读入量

按 §8.2、§8.6 静态推演。下表每行是一次上下文，入口不算委托，其余每行算一次（含 inspect，见 workspace-topology/SKILL.md:99–105）。同一上下文内去重，隔离委托重读，含每次查握手、编号或门控的 `shared/constraints.md`（表中 C，61078）。dev-workflow 固定只计入口，不展开其内部委托和参考资料。表中首列文件为 `<名称>/SKILL.md`，其余文件相对该目录，跨目录从 skills 根写起。按实际选路计入查格式、核对判据会打开的文件，故可含 A.1 存疑项。只估插件规格读入，外部项目文件列用途，无样本不估字节，工具执行不算读取脚本源码。

统一假定单仓 inline、标准交互、无里程碑、无漂移、无失败重试，用户同意继续开发，开发返回 success。按 pipeline:239–245，三个场景各阶段末核实产物存在、展示摘要、询问是否继续，均答是。编号是示例，T 由工具分配。若开发返回 partial，三个入口均停下交回待验证项，不走后续步骤（pipeline:282–288，feature/references/full-mode-steps.md:188，bugfix:344）。

#### 新项目 init · “从零做一个命令行工具，把输入中的空行删掉，做到开发完成。”

| 入口或委托（字节） | 另读文件（字节） | 小计 | 动作、确认和证据 |
| --- | --- | ---: | --- |
| 0. pipeline 27035 | C、`references/realign.md` 15428 | 103541 | 按 :110–111 确认是新项目脚手架，按 :134–148 查入口探针。无状态文件，跳过健康探针；无 `.devdocs-realign-ack`，按 pipeline/references/realign.md:197–203 委托只读扫描。 |
| 1. workspace-topology 12600 | C、`references/protocol.md` 20704 | 94382 | inspect 问拓扑，写 AGENTS.md，按协议校验声明（:67、200）。 |
| 2. verify 29622 | C、`references/schema-drift.md` 5495 | 96195 | `--schema-drift` 计一次委托。新项目无可扫产物、台账或已完成任务，假定不加载各产物版本常量文件。返回空结果后，pipeline 按 :194、213 问发布状态，答未发布。 |
| 3. requirements 22242 | C、`references/design-context.md` 7318、`references/ac-quality-rubric.md` 1251、`templates/requirements-template.md` 13354 | 105243 | 问设计资产（无），确认方案、挑战假设，问是否分段（否），确认写入 01，F-001 → REQ-001 → AC-001（删除空行）、AC-002（保留非空行）。 |
| 4. agent-memory 13150 | C、`templates/best-practices.md` 5930、`templates/memory-template.md` 3516、`templates/devdocs-state-template.md` 8585 | 92259 | 更新 AGENTS.md、CLAUDE.md 导入和编号状态，做健康自检（:101–119）。 |
| 5. workspace-topology 12600 | C、`references/protocol.md` 20704 | 94382 | reconcile 校验已声明的 inline，无变化。两项治理按 pipeline:206、218 在 01 后各走一次。 |
| 6. system-design 23431 | C、`references/design-boundary-guide.md` 3482、`templates/design-template.md` 16437、`references/solid-principles-guide.md` 5129、`references/design-review.md` 2568、`references/mte-rubric.md` 1389、`references/code-structure-conventions.md` 3294 | 116808 | 读 01，选定已有工具链，无岔路不再问（:122）。02 把 F-001 映到过滤模块、filter 接口及两个行为契约，查自评表与代码落位。 |
| 7. test-cases 15103 | C、`requirements/references/ac-quality-rubric.md` 1251、`templates/test-cases-template.md` 5868、`testing-guide/SKILL.md` 12313 | 95613 | 读 01、02，按 :169 合册、:290 查阈值。03 定义 UT-001、UT-002 各对应一条 AC，核对矩阵后请用户确认。 |
| 8. dev-tasks 16954 | C、`templates/task-template.md` 7929、`references/tar-rubric.md` 1298 | 87259 | 读 01–03，按 :172–173 建 04 和台账，问安装 hook（否）。T-1 引用过滤模块、两条 AC 与已定义的两个 UT，确认任务和审查档，问是否开发。 |
| 9. verify 29622 | C、`templates/readiness-report.md` 4226 | 94926 | 核对 01–04，D1 两条映射、D2 路径方法、D3 无环、D4 设计对应，D5 跳过。readiness-report 通过且 P1 清零才交 T-1（pipeline:226–228）。 |
| 10. dev-workflow 35557 | — | 35557 | 执行 T-1，返回提交、测试和追溯摘要。 |
| 11. verify 29622 | C、`templates/verify-report.md` 8707 | 99407 | 一次核对文档和实现。读 01–04、代码、测试与提交，重算模块引用，重新执行两个 UT 核实通过，verify-report 记 verified_commit。 |
| 12. sync 10493 | C、`references/trace-mode.md` 2929、`references/audit-mode.md` 3642 | 78142 | 按 :91–128 查矩阵、工作区、测试和提交，trace、audit、check 后确认同步。 |

委托 12 次，合计 **1193714 字节**（C × 12，其余 460778 字节）。

#### 已有项目 feature · “已有项目加小功能，给现有列表的空结果加一句提示，做到开发完成。”

两个已有项目均假定 `.devdocs-realign-ack` 有效、状态文件未越线（pipeline/references/realign.md:192–206、222–252）。入口查探针规则，不再委托 schema drift 扫描；若标记缺失或失效，须另计该委托和扫描文件。拓扑由 pipeline 检查一次并下传，子编排沿用。后置验证假定无分级争议，文档检查直接使用正文判据和工具结果，不另读 A.1 的存疑判据文件。

| 入口或委托（字节） | 另读文件（字节） | 小计 | 动作、确认和证据 |
| --- | --- | ---: | --- |
| 0. pipeline 27035 | C、`references/realign.md` 15428 | 103541 | 按 :134–148 核对升级提示和健康探针，按 :195 播报功能追加路径。 |
| 1. workspace-topology 12600 | C、`references/protocol.md` 20704 | 94382 | inspect 校验已有声明，向 pipeline 返回工作区上下文。 |
| 2. feature 18692 | C、`requirements/references/incremental-mode.md` 1310、`test-cases/SKILL.md` 15103、`dev-tasks/references/tar-rubric.md` 1298、`references/full-mode-steps.md` 6371、`templates/feature-log-template.md` 1232 | 105084 | 从 :72–96、126–164 选轻量。核对 02 和列表组件，九项信号全否，展示依据并确认轻量。按既有表和 TAR 追加，查日志格式及共用 4.5、6 步。01 的 F-002 / REQ-003 下续 AC-007，03 先定义 UT-009 并连 AC，04 再建 T-5 引用它，00-feature-log 记判定表。均由 feature 写，02 不变。 |
| 3. verify 29622 | C、`templates/readiness-report.md` 4226 | 94926 | 用户看过轻量追溯警告并确认后委托。核对 AC-007 → UT-009、T-5 路径和依赖及 02 已有列表模块，D1–D4 通过，写 readiness-report。P1 阻塞，仅 P2/P3 问是否继续。 |
| 4. dev-workflow 35557 | — | 35557 | 同意 Step 6，执行 T-5，回传测试与提交。未走 Deep 的追加文档验证（full-mode-steps.md:150–168、191）。 |
| 5. verify 29622 | C、`templates/verify-report.md` 8707 | 99407 | pipeline 委托 `--docs --impl`，一次核对 01–04、日志、实现、提交与测试。检查 AC-007 在已有模块内落地，重跑 UT-009，verify-report 记录核验提交与结论。 |
| 6. sync 10493 | C、`references/trace-mode.md` 2929、`references/audit-mode.md` 3642 | 78142 | 按 pipeline:195、208 后置同步，核对追溯矩阵、任务与测试结果，执行 trace、audit、check，确认更新。 |

委托 6 次，合计 **611039 字节**（C × 6，其余 244571 字节）。

#### 复杂 bug · “导入和汇总都把零值当空值了，请修复并做回归。”

| 入口或委托（字节） | 另读文件（字节） | 小计 | 动作、确认和证据 |
| --- | --- | ---: | --- |
| 0. pipeline 27035 | C、`references/realign.md` 15428 | 103541 | 按 :134–148 核对升级提示和健康探针，按 :196 委托 bugfix 判断复杂度。 |
| 1. workspace-topology 12600 | C、`references/protocol.md` 20704 | 94382 | inspect 校验已有声明，向 pipeline 返回工作区上下文。 |
| 2. bugfix 15380 | C、`testing-guide/SKILL.md` 12313、`code-quality/SKILL.md` 20407、`commit-convention/SKILL.md` 2384 | 111562 | 按 :51–74、149–164 确认多模块，选择拆分，核对复现输入和定位结果。按 :355–366 查测试、修复与提交规范。已有 01 的 F-003 / REQ-005 / AC-011、012 和 02 的两个模块；03 已分别定义 UT-015、016，尚缺对应回归断言。 |
| 3. dev-tasks 16954 | C、`templates/task-template.md` 7929、`references/tar-rubric.md` 1298 | 87259 | 读 01–03，04 建 T-8、T-9，各引对应模块、AC 和 UT，确认任务、依赖与档位。现役 :336–342（bugfix）未列独立 readiness 委托，无新增放行报告。 |
| 4. dev-workflow 35557 | — | 35557 | 分任务先红后绿，再集成及全量回归；未复现则重确认，未通过不提交。开发返回后由 bugfix 在 05-bugfix-log 记 BUG-003、关联编号与实际提交，核对 03 登记。 |
| 5. sync 10493 | C、`references/trace-mode.md` 2929、`references/audit-mode.md` 3642 | 78142 | 按 bugfix:387–388 修复后同步，读 03、04、缺陷记录和提交，校验追溯、审计并确认更新。 |
| 6. verify 29622 | C、`templates/verify-report.md` 8707 | 99407 | pipeline 委托 `--impl`，核对 AC-011、012、两模块设计、BUG-003 的提交与当前实现，重跑 UT-015、016，verify-report 记录核验提交与结论。 |
| 7. sync 10493 | C、`references/trace-mode.md` 2929、`references/audit-mode.md` 3642 | 78142 | 按 pipeline:196、208 做幂等补充同步，重查矩阵、任务、提交与测试结果。即使无需更新，仍与 bugfix 内部同步分计。 |

委托 7 次，合计 **687992 字节**（C × 7，其余 260446 字节）。

### A.3 术语清单

九份 SKILL.md 正文，以概念组为单位。共用项集中列，私有项按使用方列。下表裸 skill 名加行号指其 SKILL.md，C 指 shared/constraints.md。只追踪仓内赋予特定含义的名称、编号、缩写与档名，不逐个列通用技术缩写、命令参数或示例数据。存疑处保留现状供合并后对照。

#### 共用定义

| 术语 | 使用方 | 定义处 |
| --- | --- | --- |
| SSOT（Single Source of Truth，唯一权威来源） | requirements:30、32；verify:15、17；pipeline:57、58、60 | 共享约束 SSOT 指 C:2–4 的跨 skill 协议。pipeline:58 的“pipeline 治理 SSOT”另指 `pipeline/references/realign.md`，同一缩写可指共享协议或编排层的回扫治理规则，需按限定语区分 |
| devdocs、01–05、任务台账、生成区、tasks.v2/v3、K5 | 主链路与编排 | pipeline:297–306 阶段，dev-tasks:87、172–173 任务文档和迁移分界，C:610–628、640 状态与字段校验；05 依产物区分 test-run:217–225 与 bugfix:113–115 |
| F / REQ / AC、行为型 / 制品型（带档 AC，可执行 / 人工）、义务按档计算、存量 CON / US | 需求及下游 | C:405–456；requirements:217–218、325（US 仅作旧编号出现） |
| M / 里程碑、分段、milestones_pending | requirements、dev-tasks、verify、三入口 | C:457–481；requirements:238–245，pipeline:282–288 的段末停点 |
| UT / IT / E2E、Journey、追溯矩阵、变更来源 | test-cases 及下游 | test-cases:58–87、188–224。Journey 跨至少两条 REQ，变更来源指向历史提交 |
| design_context、D-XX、access_method、component_library、design_ref | requirements、system-design、dev-tasks、verify、pipeline | requirements/references/design-context.md:6–39、67–89；dev-tasks:141–155、235–243 回填 |
| Task 握手、yaml-summary-v1 信封、summary.details、partial、blockers、next_recommended | 编排与被委托方 | C:79–151；pipeline:275–288 失败与部分完成分流 |
| normalized_intent、ceremony（fast 快速档 / standard / deep）、免确认不免交代、unattended、granted_scope | requirements、system-design、dev-tasks、test-cases、feature、pipeline 的意图归一化 | C:152–165、215。交互详略与流程深度、审查档分开 |
| workspace_context、inline / shell / linked、代码根、N+1 仓 | pipeline、feature、bugfix、test-run、verify | C:159、372–380；workspace-topology:65–105、221–225 |
| review_profile（fast / guarded / audit / move）、质量地板、完成门、review_pending、inline 审查、drain 清审 | dev-tasks、test-run、verify | C:549–598 定义审查时机、五条底线和延后状态，dev-tasks:130–139 提议初值，verify:32–35 清算 |
| S1–S11、S9 Phase 1–3 / 4、embedded-headless、T1 / T2、L2 证据、EXT_REVIEWED / EXT_BLOCKED / EXT_UNRESOLVED | dev-tasks、verify | dev-workflow/references/execution-flow.md:16–33、180，dev-workflow/references/verification-flow.md:297–340、383；C:598–609 |
| 门控标记、FUTURE 三态、Recovery、realign 回扫、spec_version | requirements、verify、pipeline 及各回扫入口 | C:38–61、171–189、270–287、310–336 |
| 基线项目 / 基线态、baseline、adoption_commit、coverage_scope（post-baseline / full） | requirements、feature、pipeline、bugfix、verify | pipeline:117、feature:31–32、bugfix:141–143、verify:159–163。只统计接入后变更 |

#### 各入口的私有用语与同名差异

| 文件 | 术语 | 定义或使用位置 |
| --- | --- | --- |
| requirements | 初始 / 增量 / 背景信息模式、基线增量补全、设计资产感知、发布合规两级触发 | :49–84、112–123、311 |
| requirements | 轻量假设挑战、Generator 自检、GWT、needs review、目标 P0/P1/P2 | :161–168、286–295、316–333；requirements/templates/requirements-template.md:69–71 |
| system-design | L1 架构 / L2 模块 / L3 接口行为 / L4 数据模型、边界自查、岔路、模块号 M1、M2、关键选型 ADR-NNN | :70–136、264 |
| system-design | MTE（可维护、可测、可扩展）、SOLID+LoD 六原则三态、对抗性设计审查、INS | :340–349，system-design/references/design-review.md:25–53；:148–150 指向 insights 的优化建议 |
| dev-tasks | T、TAR（可测试 / 可验收 / 可审查）、TDD 四层、风险分类器、白色不适用、任务 P0/P1/P2 | :64–71、110–139、171–172、179–183；分层只提供风险信号 |
| test-cases | 覆盖单位、用例 P0/P1/P2、Generator 自检 | :288–297、312–325；:318 区分用例优先级和验证严重度，未逐档解释用例优先级 |
| test-run | 全量 / 按目标 / trace 追溯验证 / affected 受影响测试、比较基线、分层执行 | :51–61、79–84、153–176、194–204。这里的基线是 diff 起点 |
| verify | 四维、A 三层、B1–B4、独立行为证据、C1/C2、D1–D5 | :63–80、98–139、151–205、219–256、277–326。:199 的 B4 是实际交互，:347 又用 B4 指 IT 断言完备性 |
| verify | 盲区 / 评估者调优闭环、问题 P1/P2/P3、Blocker、DoD、verified_commit | :78、328–347、376、385、424、463；DoD 在 :385 使用，未就地展开 |
| pipeline | 六阶段治理、路由播报、治理委托、release_status、schema / health drift、ack、additive / restructuring | :39–54、100–150、206–218、297–306、331–336 |
| pipeline | Sprint Contract、可执行验收契约 | :211、220–229、303 称 test-cases 产出，test-cases 正文未命名；dev-workflow:99 则由 Test Agent 在 S1.5 生成 |
| feature、pipeline | Harness 深度 / harness_depth、最小可行 Harness、Lite 轻量 / Standard 完整（标准） / Deep 深度、档位判定表、轻量追溯警告 | feature:49–51、64–96、166–174，pipeline:152–164、406。feature:164 用 TAR 未就地展开，定义见 dev-tasks:112–118 |
| bugfix | BUG、简单 / 复杂路径、根因诊断门、复现基线、假设清单、证伪轮次、缺陷 P0/P1/P2 | :51–74、101–111、117–123、233、442–456；:233 仅列严重度档名 |

### A.4 扫描基线

按设计稿 §8.3、§8.4 顺序，每条 rg 的标准输出接 `wc -l`，统计匹配行，同一行多次匹配只算一次，不跨命令去重，不剔除协调范围。依次为 **486、192、330** 行，三个 rg 退出码均为 0。此处冻结数量，不作合并后逐行验收。

```bash
rg -nw 'dev-tasks|test-cases|test-run' skills adapters README.md docs/workflows.md docs/architecture.md
rg -n -- '/(requirements|system-design|verify|pipeline|feature|bugfix|dev-tasks|test-cases|test-run)\b[^\n]*--[a-z]' skills README.md docs/workflows.md docs/architecture.md
rg -n -- '--[a-z][a-z-]*' skills/{requirements,system-design,verify,pipeline,feature,bugfix}
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills
```

按修正后的计划（`13d5df0`）扫描 skill 库，结果为 `blocker=0 warning=5`，退出码 1。下表按输出顺序列出全部告警。大小检查只计正文的字节数，不含 A.1 计入的 frontmatter。术语告警命中迁移测试夹具第 20 行的 `review_state`。

| rule_id | file（相对 skills/） | actual | threshold |
| --- | --- | ---: | ---: |
| skill/size-cap | adversarial-review/SKILL.md | 25114 | 24000 |
| skill/size-cap | dev-workflow/SKILL.md | 33717 | 24000 |
| skill/size-cap | pipeline/SKILL.md | 26658 | 24000 |
| skill/retired-term | shared/scripts/tests/fixtures/migrate/aicode-shape/docs/devdocs/04-dev-tasks-core.md | null | null |
| skill/size-cap | verify/SKILL.md | 29311 | 24000 |

## 附录 B 合并后复测

### B.1 单阶段读入量复测

#### 架构师（设计 / 拆任务）

2026-12-17，沿用 A.1 的独立调用口径。路径相对 `skills/system-design/`，以 `wc -c` 计整文件字节，含入口 frontmatter。以下是静态必读量，未测实际会话。

| 阶段 | 计入文件、依据与字节 | 合计 | A.1 基线 | 减少 |
| --- | --- | ---: | ---: | ---: |
| 设计 | `SKILL.md` 入口 8226，`templates/design-template.md` 初始设计章节依据 16437，`references/design-boundary-guide.md` 接口行为层必过清单 3482 | 28145 | 43350 | 15205 |
| 拆任务 | `SKILL.md` 入口 8226，`references/task-breakdown.md` 逐目标拆分与写入 5161，`templates/task-template.md` 分层示例 7894，`references/tar-rubric.md` 确认前自检 1319 | 22600 | 26181 | 3581 |

与 A.1 一致，设计自查必做，按需查阅的审查问题、原则判据、代码落位约定不计。增量设计、回扫、设计稿回填和归档均属条件分支。

#### QA（verify）

2026-12-17，沿用 A.1。入口为 `skills/verify/SKILL.md`，同目录 references 下的文件列文件名，跨目录从 skills 根写起。运行与验收按原三个入口分别比较，均计整份细则。

| 阶段 | 计入文件、依据与字节 | 合计 | A.1 基线 | 减少 |
| --- | --- | ---: | ---: | ---: |
| 用例设计 | 入口 4793，`case-design.md` 设计和确认 7787，`requirements/references/ac-quality-rubric.md` 确认前自检 1251 | 13831 | 16354 | 2523 |
| 运行与验收（运行测试） | 入口 4793，`run-and-accept.md` 运行测试细则 5772 | 10565 | 10733 | 168 |
| 运行与验收（实现验收） | 入口 4793，`run-and-accept.md` 实现验收细则 5772 | 10565 | 29622 | 19057 |
| 运行与验收（UI 对齐） | 入口 4793，`run-and-accept.md` UI 对齐细则 5772 | 10565 | 29622 | 19057 |
| 文档对齐 | 入口 4793，`consistency.md` 文档对齐检查项 6956 | 11749 | 29622 | 17873 |
| 开发就绪 | 入口 4793，`consistency.md` 开发就绪检查项 6956 | 11749 | 29622 | 17873 |
| 清审 | 入口 4793，`dev-workflow/references/verification-flow.md` 补审及失败矩阵 29822 | 34615 | 59444 | 24829 |

报告与用例模板提供示例，分级细则按需查，均沿用 A.1 不计。回扫、断言完备性属条件分支。schema 漂移在 A.1 无独立基线，不列降幅。

#### BA（requirements）

2026-12-17，沿用 A.1，取初始需求、明确短输入，无特殊分支。路径相对 `skills/requirements/`。

| 阶段 | 计入文件、依据与字节 | 合计 | A.1 基线 | 减少 |
| --- | --- | ---: | ---: | ---: |
| 初始需求 | `SKILL.md` 入口 11533，:43 按 `references/design-context.md` 探测设计稿和组件库 7453，:46 逐目标及确认前按 `references/ac-quality-rubric.md` 自检 1251（计一次） | 20237 | 30811 | 10574 |

优先级说明为释义链接，正文列出章节，只有缺少 frontmatter 才要求按模板修复。与 A.1 一致，不计模板和条件分支。

**术语与组织自查（§8.7，人工判断）**。按 A.3 的两行拆为九组，三种旧模式合计一组，新增设计资产更新并入该组。保留三组名称，六组改用直述。

- 四种模式见入口「选择模式」。待确认项 `needs review` 见同名节及六个必填字段。目标 P0/P1/P2 链接模板「优先级说明」。
- 基线增量补全、设计资产感知、发布合规两级触发分别改为补基线、查设计稿和组件库、何时检查发布合规。轻量假设挑战、Generator 自检、GWT 分别改为用三个问题检验假设、逐目标及确认前自检、Given/When/Then（链接质量检查的格式定义）。
- 按 doc-organization 检查，旧命令与现行入口混用已消除，编号先释义，引言只交代产出与边界。角色、方案确认与模式表的重复说明已收拢。共享术语的定义链接到角色与验收、握手、编号及按档义务，设计资产字段链接到 schema。范围外的 `references/context-mode.md:21` 仍有旧参数的历史说明。
