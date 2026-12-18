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
| 用例设计 | 入口 4719，`case-design.md` 设计和确认 7811，`requirements/references/ac-quality-rubric.md` 确认前自检 1251 | 13781 | 16354 | 2573 |
| 运行与验收（运行测试） | 入口 4719，`run-and-accept.md` 运行测试细则 5772 | 10491 | 10733 | 242 |
| 运行与验收（实现验收） | 入口 4719，`run-and-accept.md` 实现验收细则 5772 | 10491 | 29622 | 19131 |
| 运行与验收（UI 对齐） | 入口 4719，`run-and-accept.md` UI 对齐细则 5772 | 10491 | 29622 | 19131 |
| 文档对齐 | 入口 4719，`consistency.md` 文档对齐检查项 6956 | 11675 | 29622 | 17947 |
| 开发就绪 | 入口 4719，`consistency.md` 开发就绪检查项 6956 | 11675 | 29622 | 17947 |
| 清审 | 入口 4719，`dev-workflow/references/verification-flow.md` 补审及失败矩阵 29822 | 34541 | 59444 | 24903 |

报告与用例模板提供示例，分级细则按需查，均沿用 A.1 不计。回扫、断言完备性属条件分支。schema 漂移在 A.1 无独立基线，不列降幅。

#### BA（requirements）

2026-12-17，沿用 A.1，取初始需求、明确短输入，无特殊分支。路径相对 `skills/requirements/`。

| 阶段 | 计入文件、依据与字节 | 合计 | A.1 基线 | 减少 |
| --- | --- | ---: | ---: | ---: |
| 初始需求 | `SKILL.md` 入口 11340，:42 按 `references/design-context.md` 探测设计稿和组件库 7453，:45 逐目标及确认前按 `references/ac-quality-rubric.md` 自检 1251（计一次） | 20044 | 30811 | 10767 |

优先级说明为释义链接，正文列出章节，只有缺少 frontmatter 才要求按模板修复。与 A.1 一致，不计模板和条件分支。

**术语与组织自查（§8.7，人工判断）**。按 A.3 的两行拆为九组，三种旧模式合计一组，新增设计资产更新并入该组。保留三组名称，六组改用直述。

- 四种模式见入口「选择模式」。待确认项 `needs review` 见同名节及六个必填字段。目标 P0/P1/P2 链接模板「优先级说明」。
- 基线增量补全、设计资产感知、发布合规两级触发分别改为补基线、查设计稿和组件库、何时检查发布合规。轻量假设挑战、Generator 自检、GWT 分别改为用三个问题检验假设、逐目标及确认前自检、Given/When/Then（链接质量检查的格式定义）。
- 按 doc-organization 检查，旧命令与现行入口混用已消除，编号先释义，引言只交代产出与边界。角色、方案确认与模式表的重复说明已收拢。共享术语的定义链接到角色与验收、握手、编号及按档义务，设计资产字段链接到 schema。

#### 基线复核与入口上限（§8.1、§8.2a）

终审修复后重算上述十行，文件字节与小计均吻合，十项均未超 A.1，余量最小的是运行测试（242 字节）。六个入口均满足整文件 500 行、24000 字节上限。下列第一段为在 `skills/` 执行 `wc -lc {requirements,system-design,verify,pipeline,feature,bugfix}/SKILL.md` 的输出。第二段为 B.1、B.2 共用的 `wc -c` 输出，参数即右列路径，按列出顺序一次传入。total 是文件集之和，不代表单次请求。

```text
     139   11340 requirements/SKILL.md
      75    8226 system-design/SKILL.md
      42    4719 verify/SKILL.md
     152   13021 pipeline/SKILL.md
     139    8068 feature/SKILL.md
     324   12695 bugfix/SKILL.md
     871   58069 total

   64574 shared/constraints.md
   13021 pipeline/SKILL.md
   15262 pipeline/references/realign.md
   12600 workspace-topology/SKILL.md
   20704 workspace-topology/references/protocol.md
    4719 verify/SKILL.md
    6956 verify/references/consistency.md
    5503 verify/references/schema-drift.md
   11340 requirements/SKILL.md
    7453 requirements/references/design-context.md
    1251 requirements/references/ac-quality-rubric.md
   13361 requirements/templates/requirements-template.md
    5872 requirements/references/realign.md
   13145 agent-memory/SKILL.md
    5930 agent-memory/templates/best-practices.md
    3516 agent-memory/templates/memory-template.md
    8497 agent-memory/templates/devdocs-state-template.md
    8226 system-design/SKILL.md
   16437 system-design/templates/design-template.md
    3482 system-design/references/design-boundary-guide.md
    5129 system-design/references/solid-principles-guide.md
    2568 system-design/references/design-review.md
    1389 system-design/references/mte-rubric.md
    3294 system-design/references/code-structure-conventions.md
    5060 system-design/references/realign.md
    4544 doc-organization/SKILL.md
    7811 verify/references/case-design.md
    5868 verify/templates/test-cases-template.md
   12458 testing-guide/SKILL.md
    2943 verify/references/realign.md
    5161 system-design/references/task-breakdown.md
    7894 system-design/templates/task-template.md
    1319 system-design/references/tar-rubric.md
    4462 verify/templates/readiness-report.md
   35557 dev-workflow/SKILL.md
    5772 verify/references/run-and-accept.md
    8759 verify/templates/verify-report.md
   10839 sync/SKILL.md
    2943 sync/references/trace-mode.md
    3674 sync/references/audit-mode.md
    8068 feature/SKILL.md
    1310 requirements/references/incremental-mode.md
    2795 verify/templates/unit-test-template.md
    3123 feature/references/full-mode-steps.md
    1259 feature/templates/feature-log-template.md
    2459 verify/references/p-severity-rubric.md
   12695 bugfix/SKILL.md
   20407 code-quality/SKILL.md
    2384 commit-convention/SKILL.md
   29822 dev-workflow/references/verification-flow.md
  463615 total
```

### B.2 场景读入量（§8.2）

沿用 A.2，按实际选路估算。每个上下文读下表全部文件，另加一次 C（shared/constraints.md，64574 字节），唯独开发只计入口。上下文内去重，跨委托重计。下表小计已含应计的 C；路径相对 skills/。同一次委托内返回后续做不另计。项目文件见 B.3，无样本不计字节。

| 上下文 | 除 C 外打开的文件 | 小计（字节） |
|---|---|---:|
| 入口 | `pipeline/SKILL.md`、`pipeline/references/realign.md` | 92857 |
| 拓扑 | `workspace-topology/SKILL.md`、`workspace-topology/references/protocol.md` | 97878 |
| 漂移 | `verify/SKILL.md`、`verify/references/consistency.md`、`verify/references/schema-drift.md` | 81752 |
| 需求 | `requirements/SKILL.md`、`requirements/references/design-context.md`、`requirements/references/ac-quality-rubric.md`、`requirements/templates/requirements-template.md`、`requirements/references/realign.md` | 103851 |
| 记忆 | `agent-memory/SKILL.md`、`agent-memory/templates/best-practices.md`、`agent-memory/templates/memory-template.md`、`agent-memory/templates/devdocs-state-template.md` | 95662 |
| 设计 | `system-design/SKILL.md`、`system-design/templates/design-template.md`、`system-design/references/design-boundary-guide.md`、`system-design/references/solid-principles-guide.md`、`system-design/references/design-review.md`、`system-design/references/mte-rubric.md`、`system-design/references/code-structure-conventions.md`、`system-design/references/realign.md`、`doc-organization/SKILL.md` | 114703 |
| 用例 | `verify/SKILL.md`、`verify/references/case-design.md`、`requirements/references/ac-quality-rubric.md`、`verify/templates/test-cases-template.md`、`testing-guide/SKILL.md`、`verify/references/realign.md` | 99624 |
| 拆分 | `system-design/SKILL.md`、`system-design/references/task-breakdown.md`、`system-design/templates/task-template.md`、`system-design/references/tar-rubric.md`、`system-design/references/realign.md` | 92234 |
| 就绪 | `verify/SKILL.md`、`verify/references/consistency.md`、`verify/templates/readiness-report.md` | 80711 |
| 开发 | `dev-workflow/SKILL.md` | 35557 |
| 验收 | `verify/SKILL.md`、`verify/references/run-and-accept.md`、`verify/templates/verify-report.md` | 83824 |
| 联合验收 | `verify/SKILL.md`、`verify/references/run-and-accept.md`、`verify/references/consistency.md`、`verify/templates/verify-report.md` | 90780 |
| 同步 | `sync/SKILL.md`、`sync/references/trace-mode.md`、`sync/references/audit-mode.md` | 82030 |
| 轻量 | `feature/SKILL.md`、`requirements/references/incremental-mode.md`、`verify/templates/unit-test-template.md`、`verify/references/case-design.md`、`system-design/templates/task-template.md`、`feature/references/full-mode-steps.md`、`feature/templates/feature-log-template.md`、`verify/templates/readiness-report.md`、`verify/references/p-severity-rubric.md`、`pipeline/SKILL.md` | 116776 |
| 修复 | `bugfix/SKILL.md`、`testing-guide/SKILL.md`、`code-quality/SKILL.md`、`commit-convention/SKILL.md`、`system-design/SKILL.md` | 120744 |

| 请求 | 上下文顺序（从 0 开始，入口不算委托） | 委托 A.2 → B.2 | A.2 字节 | B.2 字节 | 增减字节 |
|---|---|---:|---:|---:|---:|
| 新项目 | 入口 → 拓扑 → 漂移 → 需求 → 记忆 → 拓扑 → 设计 → 用例 → 拆分 → 就绪 → 开发 → 联合验收 → 同步 | 12 → 12 | 1193714 | 1165517 | -28197 |
| 小功能 | 入口 → 拓扑 → 轻量 → 就绪 → 开发 → 联合验收 → 同步 | 6 → 6 | 611039 | 596589 | -14450 |
| 复杂缺陷 | 入口 → 拓扑 → 修复 → 拆分 → 开发 → 同步 → 验收 → 同步 | 7 → 7 | 687992 | 687154 | -838 |

相对 A.2，三条链路委托数均不变，次数变化贡献均为 0。C 每份增加 3496 字节（64574 − 61078），计入次数恰与委托次数相同（入口计 C，开发不计）。

| 请求 | C 增量 | 其余规格 B.2 − A.2 | 合计增减 |
|---|---:|---:|---:|
| 新项目 | 12 × 3496 = 41952 | 390629 − 460778 = −70149 | −28197 |
| 小功能 | 6 × 3496 = 20976 | 209145 − 244571 = −35426 | −14450 |
| 复杂缺陷 | 7 × 3496 = 24472 | 235136 − 260446 = −25310 | −838 |

新项目和小功能收尾各委托一次 verify（运行与验收、文档对齐），入口、报告模板和 C 各计一次。复杂缺陷仍只验实现。生成 01～04 时查相应 realign 中的当前版本，设计另查文档组织，沿用 A.2 的审查和模板选路。轻量在调用方核对交接表、报告格式和分级，选单元模板；修复按 bugfix:240 查拆任务前置。与 A.2 相同，文档层直接核对正文及已有工具结果，假定无须另查 ADR 算法、孤立编号实现或分级细则。复杂缺陷沿用已有回归编号，开发内部清审虽在 B.3 展开，按 A.2 不另加委托或字节。上述合计不外推到缺编号、重试或开发内部实际用量。

### B.3 三个请求（§8.6）

**静态推演，未实跑**。步骤号对应 B.2 的上下文，所读入口、reference、模板逐步按该表展开。沿用 A.2 的项目状态、用户同意、标准交互及开发成功假设。以下编号、方法、结果都是示例。推演到交接不明处列出条件，后续按成功分支估算，不作实际放行证明。以下裸名和行号指 skills 下相应 SKILL.md，C 同上。

**共用步骤**。0 pipeline:18–74 据原话和 00-context（如有）、01～04、代码、台账及报告时效选路，首次委托前说明路由、链路与排除依据。1 workspace-topology inspect 核对声明，首次问模式和代码根，选单仓 inline，回传 workspace_context。入口按 pipeline/references/realign.md:182–218 查升级标记和健康探针。两个已有项目标记有效、健康无警报。每次 Task 在 task 中写阶段和范围，交路径、编号与摘要，子代理自读原件。跨界写入或未授权决策先确认（C:181、208–214）。每步核实产物、展示摘要，成功沿授权继续；失败展示阻塞，请选修复、可跳项或终止；partial 原样交回待确认与续做建议，停止后续验收、同步。记忆更新例外见 pipeline:86。

**新项目**。“从零做一个命令行工具，把输入中的空行删掉，做到开发完成。”

- 0–2 无已有实现，选 init。首次无标记，QA verify（schema 漂移）经 consistency 到 schema-drift，空项目无版本项可比，未读各产物常量。问发布状态，答未发布。
- 3 BA requirements（初始）查设计资产，答无。确认拆解方案，用三个问题核实空行定义、空白字符和非空行顺序，逐目标自检，问分段（否）并确认写 01 §0、F-001 → REQ-001 → AC-001 删除空行、AC-002 保留非空行。
- 4 agent-memory 按未发布更新 AGENTS.md、CLAUDE.md 导入和状态规则，5 workspace-topology reconcile 核实已有声明，不重复问。
- 6 架构师 system-design（设计）读 01，沿用已有工具链，无选型分歧。02 §4 过滤模块关联 F-001，§5 定义 filter，§9 以两条 AC 举例，自查边界、原则、代码落位。7 QA verify（用例设计）核对签名，确认单元类型和最终矩阵，03 合册定义 UT-001、UT-002，各引对应 AC，交建议测试文件。
- 8 架构师 system-design（拆任务）读 01～03，检查任务可验收性，确认粒度、范围、依赖、审查档与单册。建 04 主册和台账，问安装 hook（否），工具分配 T-1，指向 src/filter.ts 的 filter 和上述两条 AC、UT。
- 9 QA verify（开发就绪）读 01～04、台账。D1 两条 AC 均有测试，D2 文件与方法明确，D3 无环，D4 模块存在、路径相符且无孤卡，D5 未分段跳过。readiness-report 通过、P1 为零、T-1 范围和 03 矩阵路径齐备才放行（pipeline:95–98）。10 dev-workflow 批量执行，交完成门证明、提交、测试结果与追溯变更。
- 11 QA verify（运行与验收、文档对齐）查 01、02、03、已有 05、提交与当前实现，重跑两个 UT，核对删除与保留行为，再重算原话到 01、01 到 02、AC 到 03 三层映射并报缺口，同一份 verify-report 记两个维度和 verified_commit。12 sync 核对矩阵、任务、工作区、测试和提交，追溯、审计、检查后确认补充同步。

**已有项目**。“已有项目加小功能，给现有列表的空结果加一句提示，做到开发完成。”

- 0–2 选 feature，复用拓扑。feature:46–94 查 01～04、列表组件和调用方，四项深度信号、五项完整信号均否，展示逐项依据，用户选轻量。按编号扫描、单元模板、矩阵和任务模板直接追加，不委托 BA、QA 设计或架构师拆分。01 既有 F-002 / REQ-003 下续 AC-007，02 已有列表模块不改，03 先定义 UT-009 验空结果文案，04 再建 T-5 引用 AC-007、UT-009 和 src/list.ts 的 emptyText。提示未更新设计、最小用例的追溯局限，请用户确认。缺挂载目标、缺所需 03 或发现架构影响即停下重选。
- 3 QA verify（开发就绪）复核 AC-007 → UT-009、T-5 文件方法、依赖无环与 02 落位，D5 跳过。feature 按 full-mode-steps:20–28 查 readiness-report，有 P1 或无通过证据即停，仅有警告请用户决定。假定通过且无警告，编号闭合不代表更新了 02。记 00-feature-log 判定表，询问是否开发，答是。
- 4 dev-workflow 执行 T-5，交完成门、提交和测试证据。5 pipeline 交 QA（运行与验收、文档对齐）重跑 UT-009，对照当前实现与 05，无稿不做截图对齐。再查三层映射与日志，核实已有模块承载新增行为，分维度写入同一份 verify-report。6 sync 同新项目末步。

**复杂缺陷**。“导入和汇总都把零值当空值了，请修复并做回归。”

- 0–2 pipeline 交 bugfix。固定输入 0、空值对照及环境，核对导入和汇总两个模块，请用户确认复杂路径。列假设，分别检查零值是否被判空，证实后确认定位。不能复现先重确认，两轮全被证伪停下问拆诊断任务或补线索。
- 3 已有 01 的 F-003 / REQ-005 / AC-011、AC-012，02 的导入与汇总，03 的 UT-015、UT-016 已定义，缺回归断言。若缺 01 或 02，停下请授权后补需求或设计；仅缺编号则直接委托 verify（用例设计），按 case-design、AC 质量规则补 03 和矩阵，复核再拆。主路径由 system-design（拆任务）核对前置，确认范围、依赖和档位，04 建 T-8（src/import.ts，parseValue，AC-011，UT-015）与 T-9（src/summary.ts，sumValues，AC-012，UT-016）。编号闭合到 04，bugfix:240–242 未列 readiness-report，不能声称已通过开发就绪。
- 4 假定取得可执行任务及提交授权。dev-workflow 分任务先红后绿，测试未复现即停。设 T-8 为 guarded，在上游提交登记后处于 review_pending。到审查边界，驱动开发的会话中途委托 verify（清审）。QA 按 verify:28、dev-workflow/references/verification-flow.md:469–485 收集全部待审卡，取登记提交范围，补独立审查，按失败矩阵逐卡判定。空差异、证据无效或阻塞均不转完成。QA 把结论和拟迁移的 status、ext_review_state 放进 summary.details，交回驱动 dev-workflow 的会话。由该会话按 C:607–611、627–630 落账，本批 T-8 通过才转已完成再续跑 T-9；其他批次逐级上交。QA、Test、Impl 子代理均不写状态。集成和全量回归通过后交测试、修复提交与完成门证据。
- 2 续办 Step 6–7，05-bugfix-log 的 BUG-003 关联目标、回归编号、根因和实际修复提交，核对 03，问是否提交，测试未过不得提交。5 bugfix 委托 sync 确认追溯更新。6 pipeline 交 QA（运行与验收，验实现）从提交回查现行代码，重跑 UT-015、016，核对零值与空值两种结果，交 verify-report。7 pipeline 再委托 sync 做幂等检查与确认。

#### 推演发现（只记录）

1. system-design:75 拆任务交 QA 检查就绪，bugfix:241–242 取得任务后直接转开发。pipeline:91 明确要求新增功能放行，未明确缺陷是否也适用，复杂缺陷无法据此证明就绪报告闭合。
2. 已消除。bugfix:196、261 允许仅补断言时沿用原测试编号。
3. bugfix:200、242 将询问提交放在开发返回之后，dev-workflow:107–108、283–285 已在开发中提交。事后询问无法覆盖首次代码提交，未授权时须按 C:181 在动作前确认。
4. 已消除。pipeline:78 与 verify:17 约定一次委托依序执行，两个维度共用同一份报告。
5. pipeline:143 要求 bugfix 场景填功能三档，bugfix:78–80 只判简单或复杂，未给两种判定的映射。不能据复杂度推定功能档。
6. dev-workflow:103、263 尚用旧参数调用验收与清审，与 C:179–180 的握手规则未对齐。属 §7，以上清审按写权协议推演，未验证合并后的实际调用。

### B.4 悬空引用与子指令（§8.3、§8.4）

仓根原样执行 A.4 三条 rg，均退出 0。按匹配行逐条列文件、行号、命中词与理由，同一行多次命中归一行，跨命令不去重。三组分别 486 → 253、192 → 60、330 → 82 行。第一组 44 行、第二组 53 行在 §7 需协调文件内，第三组无。其余未发现将已删 skill 用作调用、委托或链接，也未发现要求给六个入口传阶段或维度参数。两项按本分支判据通过；§7 合并点仍须重扫。命令不覆盖 docs/superpowers/specs、docs/audits 等历史文档，不能据此推断历史文档零命中。

health-lint 退出 1，blocker=0、warning=27。A.4 的 pipeline、verify 大小告警消失，保留 adversarial-review、dev-workflow 大小和迁移夹具旧词三项。新增 22 条参数引用及 2 条死链全在 dev-workflow，§7 外无新增。

#### 旧名（253 行）

```bash
rg -nw 'dev-tasks|test-cases|test-run' skills adapters README.md docs/workflows.md docs/architecture.md
```

| 文件与行号 | 命中 | 理由 |
|---|---|---|
| `README.md:123` | `dev-tasks、test-cases、test-run` | 说明旧入口合并去向。 |
| `README.md:138` | `dev-tasks` | 引用任务文档名。 |
| `adapters/agy/test.sh:16` | `dev-tasks` | 使用任务来源协议值。 |
| `adapters/agy/test.sh:45` | `dev-tasks` | 引用任务文档名。 |
| `adapters/claude/test.sh:16` | `dev-tasks` | 使用任务来源协议值。 |
| `adapters/claude/test.sh:17` | `dev-tasks` | 使用暂缓记录的操作方标识。 |
| `adapters/claude/test.sh:37` | `dev-tasks` | 引用任务文档名。 |
| `adapters/claude/test.sh:38` | `dev-tasks` | 引用任务文档名。 |
| `adapters/codex/test.sh:16` | `dev-tasks` | 使用任务来源协议值。 |
| `adapters/codex/test.sh:17` | `dev-tasks` | 使用暂缓记录的操作方标识。 |
| `adapters/opencode/test.mjs:24` | `dev-tasks` | 使用任务来源协议值。 |
| `adapters/pi/test.mjs:24` | `dev-tasks` | 使用任务来源协议值。 |
| `adapters/pi/test.mjs:76` | `dev-tasks` | 引用任务文档名。 |
| `docs/architecture.md:33` | `dev-tasks` | 引用任务文档名。 |
| `docs/architecture.md:221` | `dev-tasks` | 引用任务文档名。 |
| `docs/workflows.md:77` | `dev-tasks` | 引用任务文档名。 |
| `docs/workflows.md:138` | `dev-tasks` | 引用任务文档名。 |
| `docs/workflows.md:168` | `test-cases` | 引用用例文档名。 |
| `docs/workflows.md:189` | `test-cases` | 引用用例文档名。 |
| `skills/agent-memory/SKILL.md:73` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:70` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:79` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:111` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:112` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:134` | `test-cases` | 引用用例文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:135` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:143` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/devdocs-state-template.md:158` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/memory-template.md:73` | `dev-tasks` | 引用任务文档名。 |
| `skills/agent-memory/templates/memory-template.md:74` | `dev-tasks` | 引用任务文档名。 |
| `skills/backlog/SKILL.md:29` | `dev-tasks` | 引用任务文档名。 |
| `skills/backlog/SKILL.md:80` | `dev-tasks` | 示例是既存 target_flow 值。 |
| `skills/compound/SKILL.md:58` | `dev-tasks` | 引用任务文档名。 |
| `skills/dev-flow/SKILL.md:175` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-flow/SKILL.md:177` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/CLAUDE.md:5` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/CLAUDE.md:9` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/SKILL.md:3` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/SKILL.md:41` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/SKILL.md:46` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/SKILL.md:85` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/SKILL.md:89` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/SKILL.md:98` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/SKILL.md:120` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/SKILL.md:147` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/SKILL.md:184` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/SKILL.md:217` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/SKILL.md:220` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/SKILL.md:324` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/SKILL.md:325` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/SKILL.md:326` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/SKILL.md:329` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/SKILL.md:397` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/SKILL.md:400` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/references/auto-mode.md:38` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/references/auto-mode.md:39` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/references/auto-mode.md:81` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/execution-flow.md:41` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/execution-flow.md:68` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/execution-flow.md:69` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/execution-flow.md:70` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/execution-flow.md:165` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/inline-entry.md:11` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/references/inline-entry.md:19` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/references/inline-entry.md:47` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/references/inline-entry.md:54` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/references/inline-entry.md:99` | `test-cases` | §7 需协调，引用用例文档名。 |
| `skills/dev-workflow/references/task-orchestration.md:29` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/references/task-orchestration.md:133` | `dev-tasks` | §7 需协调，开发侧仍提及旧拆任务入口。 |
| `skills/dev-workflow/references/task-orchestration.md:165` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/task-orchestration.md:228` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/task-orchestration.md:344` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/task-orchestration.md:345` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/task-orchestration.md:346` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/task-orchestration.md:464` | `test-run` | §7 需协调，开发侧仍提及旧测试入口。 |
| `skills/dev-workflow/references/task-orchestration.md:543` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/dev-workflow/references/task-orchestration.md:598` | `dev-tasks` | §7 需协调，引用任务文档名。 |
| `skills/feature/SKILL.md:79` | `dev-tasks` | 引用任务文档名。 |
| `skills/feature/templates/feature-log-template.md:39` | `test-cases` | 引用用例文档名。 |
| `skills/feature/templates/feature-log-template.md:40` | `dev-tasks` | 引用任务文档名。 |
| `skills/onboard/SKILL.md:289` | `dev-tasks` | 引用任务文档名。 |
| `skills/onboard/SKILL.md:290` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/references/realign-scope-health.md:216` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/references/realign-scope-health.md:222` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/references/realign.md:53` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/references/realign.md:103` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/references/realign.md:117` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/references/realign.md:124` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/references/realign.md:141` | `dev-tasks` | 引用任务文档名。 |
| `skills/pipeline/scripts/health-lint.py:793` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:794` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:795` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:796` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:811` | `test-cases` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:812` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:820` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:826` | `test-cases` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:908` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/pipeline/scripts/health-lint.py:909` | `dev-tasks` | 检查器用样例验证文档布局。 |
| `skills/refactor/references/rewrite-flow.md:73` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/SKILL.md:158` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/references/error-handling.md:38` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/references/realign.md:26` | `dev-tasks` | 引用任务文档名。 |
| `skills/retrofit/references/version-migration.md:20` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/references/version-migration.md:21` | `dev-tasks` | 引用任务文档名。 |
| `skills/retrofit/references/version-migration.md:39` | `dev-tasks` | 引用任务文档名。 |
| `skills/retrofit/references/version-migration.md:45` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/references/version-migration.md:54` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/references/version-migration.md:61` | `dev-tasks` | 引用任务文档名。 |
| `skills/retrofit/references/version-migration.md:76` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/references/version-migration.md:112` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/references/version-migration.md:135` | `test-cases、dev-tasks` | 沿用 03、04 的 generated_by 协议值。 |
| `skills/retrofit/templates/retrofit-report-template.md:28` | `test-cases` | 引用用例文档名。 |
| `skills/retrofit/templates/retrofit-report-template.md:29` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/constraints.md:366` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/constraints.md:412` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/constraints.md:659` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/constraints.md:660` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/constraints.md:663` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/devdocs-layout.md:37` | `test-cases` | 引用用例文档名。 |
| `skills/shared/devdocs-layout.md:38` | `test-cases` | 引用用例文档名。 |
| `skills/shared/devdocs-layout.md:39` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/devdocs-layout.md:40` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/devdocs-layout.md:61` | `test-cases、dev-tasks` | 引用用例文档名。 |
| `skills/shared/scripts/keellib/gates.py:19` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/gates.py:21` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/migrate.py:33` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/migrate.py:124` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/migrate.py:132` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/migrate.py:266` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/keellib/render.py:32` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/render.py:67` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/render.py:74` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/render.py:75` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/schema.py:169` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/keellib/store.py:19` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/keellib/store.py:192` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/fixtures/migrate/aicode-shape/docs/devdocs/04-dev-tasks-core.md:2` | `dev-tasks` | 记录产物生成者标识。 |
| `skills/shared/scripts/tests/fixtures/migrate/aicode-shape/docs/devdocs/04-dev-tasks.md:2` | `dev-tasks` | 记录产物生成者标识。 |
| `skills/shared/scripts/tests/fixtures/migrate/aicode-shape/docs/devdocs/04-dev-tasks.md:11` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/fixtures/migrate/keel-template/docs/devdocs/04-dev-tasks.md:2` | `dev-tasks` | 记录产物生成者标识。 |
| `skills/shared/scripts/tests/test_donegate.py:21` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_events.py:15` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_events.py:40` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_events.py:83` | `dev-tasks` | 使用暂缓记录的操作方标识。 |
| `skills/shared/scripts/tests/test_gates.py:17` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_gates.py:109` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_gates.py:170` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_gates.py:265` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_gates.py:278` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_migrate.py:72` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_migrate.py:120` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_migrate.py:131` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_migrate.py:181` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_migrate.py:192` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_migrate.py:193` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_migrate.py:201` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_migrate.py:204` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_migrate.py:228` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_render.py:10` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_render.py:45` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_render.py:68` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_render.py:115` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_render.py:123` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_render.py:133` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_render.py:135` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_schema.py:8` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_schema.py:131` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_schema.py:133` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_store.py:86` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_store.py:93` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_store.py:101` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_store.py:104` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_store.py:113` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_store.py:138` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_store.py:205` | `dev-tasks` | 引用任务文档名。 |
| `skills/shared/scripts/tests/test_store.py:257` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_store.py:266` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_tasks.py:24` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_tasks.py:36` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/shared/scripts/tests/test_tasks.py:64` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/sync/SKILL.md:147` | `test-cases` | 引用用例文档名。 |
| `skills/sync/SKILL.md:148` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/SKILL.md:175` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/SKILL.md:176` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/absorb-mode.md:40` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/absorb-mode.md:41` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/absorb-mode.md:42` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/absorb-mode.md:43` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/absorb-mode.md:55` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/absorb-mode.md:79` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/absorb-mode.md:100` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/absorb-mode.md:101` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/absorb-mode.md:102` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:36` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/archive.md:37` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:57` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/archive.md:58` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:64` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/archive.md:65` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:233` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:235` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:247` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:248` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:296` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/archive.md:297` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/archive.md:407` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/archive.md:408` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/examples.md:7` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/examples.md:22` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/examples.md:149` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/examples.md:150` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/examples.md:180` | `dev-tasks` | 引用任务文档名。 |
| `skills/sync/references/examples.md:181` | `test-cases` | 引用用例文档名。 |
| `skills/sync/references/trace-mode.md:18` | `test-cases` | 引用用例文档名。 |
| `skills/system-design/SKILL.md:68` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/references/incremental-design.md:35` | `test-cases` | 引用用例文档名。 |
| `skills/system-design/references/incremental-design.md:36` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/references/incremental-design.md:44` | `test-cases` | 引用用例文档名。 |
| `skills/system-design/references/incremental-design.md:45` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/references/incremental-design.md:100` | `test-cases` | 引用用例文档名。 |
| `skills/system-design/references/incremental-design.md:101` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/references/realign.md:15` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/references/realign.md:54` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/references/task-breakdown.md:33` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/references/task-breakdown.md:35` | `dev-tasks` | 使用任务来源协议值。 |
| `skills/system-design/templates/archive-rules.md:18` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/templates/task-template.md:5` | `dev-tasks` | 引用任务文档名。 |
| `skills/system-design/templates/task-template.md:11` | `dev-tasks` | 记录产物生成者标识。 |
| `skills/testing-guide/SKILL.md:126` | `test-cases` | 引用用例文档名。 |
| `skills/testing-guide/SKILL.md:131` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/case-design.md:32` | `test-cases` | 记录产物生成者标识。 |
| `skills/verify/references/case-design.md:36` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/case-design.md:46` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/case-design.md:58` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/case-design.md:61` | `test-cases` | 链接指向现存用例模板。 |
| `skills/verify/references/consistency.md:54` | `dev-tasks` | 引用任务文档名。 |
| `skills/verify/references/consistency.md:61` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/consistency.md:67` | `dev-tasks` | 引用任务文档名。 |
| `skills/verify/references/impl-completeness-rubric.md:9` | `test-cases、dev-tasks` | 引用用例文档名。 |
| `skills/verify/references/impl-completeness-rubric.md:26` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/run-and-accept.md:7` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/run-and-accept.md:10` | `dev-tasks` | 引用任务文档名。 |
| `skills/verify/references/schema-drift.md:15` | `test-cases` | 引用用例文档名。 |
| `skills/verify/references/schema-drift.md:16` | `dev-tasks` | 引用任务文档名。 |
| `skills/verify/references/schema-drift.md:37` | `dev-tasks` | 引用任务文档名。 |
| `skills/verify/templates/readiness-report.md:13` | `test-cases、dev-tasks` | 引用用例文档名。 |
| `skills/verify/templates/readiness-report.md:53` | `dev-tasks` | 引用任务文档名。 |
| `skills/verify/templates/readiness-report.md:81` | `dev-tasks` | 引用任务文档名。 |
| `skills/verify/templates/test-cases-template.md:3` | `test-cases` | 引用用例文档名。 |
| `skills/verify/templates/test-cases-template.md:11` | `test-cases` | 记录产物生成者标识。 |
| `skills/verify/templates/verify-report.md:18` | `test-cases` | 引用用例文档名。 |
| `skills/verify/templates/verify-report.md:144` | `test-cases` | 引用用例文档名。 |

#### 调用形式（60 行）

```bash
rg -n -- '/(requirements|system-design|verify|pipeline|feature|bugfix|dev-tasks|test-cases|test-run)\b[^\n]*--[a-z]' skills README.md docs/workflows.md docs/architecture.md
```

| 文件与行号 | 命中 | 理由 |
|---|---|---|
| `skills/agent-memory/SKILL.md:119` | `--target、--fix` | 参数交给健康检查脚本。 |
| `skills/agent-memory/SKILL.md:134` | `--target、--baseline-init` | 参数交给健康检查脚本。 |
| `skills/bugfix/SKILL.md:22` | `--realign` | 参数交给开发流程。 |
| `skills/dev-workflow/CLAUDE.md:9` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:103` | `--impl、--ui` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:180` | `--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:181` | `--ui` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:211` | `--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:212` | `--ui、--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:217` | `--fields` | §7 需协调，参数选择台账列。 |
| `skills/dev-workflow/SKILL.md:220` | `--trace、--affected` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/SKILL.md:249` | `--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:262` | `--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:263` | `--review、--external-review、--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/SKILL.md:324` | `--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/SKILL.md:325` | `--affected` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/SKILL.md:326` | `--affected、--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/SKILL.md:329` | `--skip-trace、--affected、--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/auto-mode.md:81` | `--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/auto-mode.md:109` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/execution-flow.md:30` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/execution-flow.md:41` | `--affected、--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/execution-flow.md:68` | `--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/execution-flow.md:69` | `--affected` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/execution-flow.md:70` | `--affected、--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/execution-flow.md:130` | `--ui` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/execution-flow.md:164` | `--impl、--ui` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/execution-flow.md:165` | `--affected、--impl` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/execution-flow.md:169` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/execution-flow.md:176` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/execution-flow.md:185` | `--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/executor-mode.md:34` | `--ui` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/executor-mode.md:49` | `--ui` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:37` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:84` | `--readiness` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:128` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:133` | `--review-profile` | §7 需协调，开发侧指定审查档。 |
| `skills/dev-workflow/references/task-orchestration.md:165` | `--affected、--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/task-orchestration.md:228` | `--skip-trace、--affected、--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/task-orchestration.md:230` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:250` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:297` | `--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:344` | `--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/task-orchestration.md:345` | `--affected` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/task-orchestration.md:346` | `--trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/task-orchestration.md:359` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/task-orchestration.md:464` | `--affected、--trace、--skip-trace` | §7 需协调，开发侧沿用旧测试调用。 |
| `skills/dev-workflow/references/task-orchestration.md:610` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/ui-quality-checklist.md:74` | `--ui、--live` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/ui-quality-checklist.md:84` | `--ui、--live` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/verification-flow.md:25` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/verification-flow.md:27` | `--impl` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/verification-flow.md:104` | `--ui` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/verification-flow.md:299` | `--review-drain、--review、--external-review` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/verification-flow.md:357` | `--review-drain、--diff-range` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/dev-workflow/references/verification-flow.md:469` | `--review-drain` | §7 需协调，开发侧沿用旧验收或清审调用。 |
| `skills/feature/SKILL.md:27` | `--realign` | 参数交给开发流程。 |
| `skills/pipeline/SKILL.md:100` | `--review` | 参数交给开发流程。 |
| `skills/pipeline/scripts/health-lint.py:310` | `--foo` | 检查器注释举反例。 |
| `skills/shared/scripts/keellib/tasks.py:53` | `--milestone` | 参数属于建卡命令。 |

#### 独立参数（82 行）

```bash
rg -n -- '--[a-z][a-z-]*' skills/{requirements,system-design,verify,pipeline,feature,bugfix}
```

| 文件与行号 | 命中 | 理由 |
|---|---|---|
| `skills/bugfix/SKILL.md:22` | `--realign` | 参数属于 dev-workflow 内部接口。 |
| `skills/bugfix/SKILL.md:129` | `--test` | npm 筛选回归用例。 |
| `skills/feature/SKILL.md:27` | `--realign` | 参数属于 dev-workflow 内部接口。 |
| `skills/feature/references/full-mode-steps.md:28` | `--review` | 参数属于 dev-workflow 内部接口。 |
| `skills/pipeline/SKILL.md:100` | `--review` | 参数属于 dev-workflow 内部接口。 |
| `skills/pipeline/references/health-lint-implementation.md:6` | `--skills-dir` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:39` | `--skills-dir` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:43` | `--help` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:46` | `--target、--changed-only、--fix` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:47` | `--skills-dir` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:52` | `--target` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:53` | `--skills-dir、--target` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:54` | `--baseline-init、--since-baseline` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:55` | `--changed-only` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:56` | `--fix` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:57` | `--selftest` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:75` | `--since-baseline、--baseline-init` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:76` | `--baseline-init` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:77` | `--changed-only` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:96` | `--flag` | 描述悬空参数判据。 |
| `skills/pipeline/references/health-lint-implementation.md:104` | `--size-cap` | 命中章节锚点。 |
| `skills/pipeline/references/health-lint-implementation.md:146` | `--baseline-init` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:180` | `--format、--since` | Git 查询或子模块参数。 |
| `skills/pipeline/references/health-lint-implementation.md:181` | `--since` | Git 查询或子模块参数。 |
| `skills/pipeline/references/health-lint-implementation.md:193` | `--unified` | Git 查询或子模块参数。 |
| `skills/pipeline/references/health-lint-implementation.md:269` | `--is-ancestor` | Git 查询或子模块参数。 |
| `skills/pipeline/references/health-lint-implementation.md:271` | `--is-ancestor` | Git 查询或子模块参数。 |
| `skills/pipeline/references/health-lint-implementation.md:285` | `--init` | Git 查询或子模块参数。 |
| `skills/pipeline/references/health-lint-implementation.md:295` | `--target、--baseline-init` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:296` | `--target、--since-baseline` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:301` | `--baseline-init` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/health-lint-implementation.md:305` | `--since-baseline` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/realign-scope-health.md:60` | `--target` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/realign-scope-health.md:61` | `--fix` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/realign-scope-health.md:62` | `--baseline-init` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/realign-scope-health.md:63` | `--changed-only` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/realign-scope-health.md:64` | `--since-baseline` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/references/realign-scope-health.md:140` | `--archive` | 归档参数属于 sync。 |
| `skills/pipeline/references/realign-scope-health.md:243` | `--hard` | Git 恢复示例。 |
| `skills/pipeline/references/realign-scope-health.md:297` | `--archive` | 归档参数属于 sync。 |
| `skills/pipeline/references/realign.md:47` | `--all、--realign` | 参数属于 dev-workflow 内部接口。 |
| `skills/pipeline/references/realign.md:55` | `--dry-run` | keel 迁移参数。 |
| `skills/pipeline/references/realign.md:57` | `--map-status` | keel 迁移参数。 |
| `skills/pipeline/references/realign.md:58` | `--apply、--allow-partial` | keel 迁移参数。 |
| `skills/pipeline/references/realign.md:59` | `--apply` | keel 迁移参数。 |
| `skills/pipeline/scripts/health-lint.py:8` | `--target` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:11` | `--skills-dir` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:18` | `--apply、--baseline-init、--since-baseline` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:184` | `--changed-only` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:191` | `--name-only` | Git 查询或子模块参数。 |
| `skills/pipeline/scripts/health-lint.py:198` | `--show-toplevel` | Git 查询或子模块参数。 |
| `skills/pipeline/scripts/health-lint.py:199` | `--full-name` | Git 查询或子模块参数。 |
| `skills/pipeline/scripts/health-lint.py:200` | `--name-only、--others、--exclude-standard、--full-name` | Git 查询或子模块参数。 |
| `skills/pipeline/scripts/health-lint.py:304` | `--flag` | 检查器说明匹配规则。 |
| `skills/pipeline/scripts/health-lint.py:310` | `--foo` | 注释举旧调用反例。 |
| `skills/pipeline/scripts/health-lint.py:381` | `--park` | 指向 backlog 操作。 |
| `skills/pipeline/scripts/health-lint.py:387` | `--from-prd` | 正则检测已退役入口。 |
| `skills/pipeline/scripts/health-lint.py:639` | `--archive` | 检查器建议用 sync 归档。 |
| `skills/pipeline/scripts/health-lint.py:895` | `--ghost` | 自测故意造悬空参数。 |
| `skills/pipeline/scripts/health-lint.py:1011` | `--target` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:1012` | `--changed-only` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:1013` | `--fix` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:1014` | `--selftest` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:1015` | `--baseline-init` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:1016` | `--since-baseline` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:1017` | `--skills-dir` | 健康检查脚本的选项或说明。 |
| `skills/pipeline/scripts/health-lint.py:1018` | `--target` | 健康检查脚本的选项或说明。 |
| `skills/requirements/references/context-mode.md:29` | `--baseline-update` | 明确否定新增此入口。 |
| `skills/requirements/templates/requirements-template.md:309` | `--p95` | 性能脚本示例参数。 |
| `skills/system-design/references/task-breakdown.md:35` | `--profile、--title、--source、--depends、--milestone、--layer` | keel 任务命令参数。 |
| `skills/system-design/references/task-breakdown.md:36` | `--depends` | keel 任务命令参数。 |
| `skills/system-design/templates/archive-rules.md:3` | `--archive` | 归档参数属于 sync。 |
| `skills/system-design/templates/archive-rules.md:12` | `--archive` | 归档参数属于 sync。 |
| `skills/system-design/templates/archive-rules.md:13` | `--archive` | 归档参数属于 sync。 |
| `skills/verify/SKILL.md:28` | `--diff-range、--review-drain-` | 查询提交范围及引用清审标题锚点。 |
| `skills/verify/references/consistency.md:79` | `--fields` | keel 任务命令参数。 |
| `skills/verify/references/realign.md:65` | `--realign` | 参数属于 dev-workflow 内部接口。 |
| `skills/verify/references/realign.md:76` | `--realign` | 参数属于 dev-workflow 内部接口。 |
| `skills/verify/references/run-and-accept.md:10` | `--name-only` | Git 查询或子模块参数。 |
| `skills/verify/references/schema-drift.md:37` | `--status` | keel 任务命令参数。 |
| `skills/verify/references/schema-drift.md:41` | `--realign` | 参数属于 dev-workflow 内部接口。 |
| `skills/verify/references/schema-drift.md:43` | `--realign` | 参数属于 dev-workflow 内部接口。 |

### B.5 术语去向与文档组织（§8.7）

**未满足全部表述条件**。按 A.3 每个表格数据行算一个概念组（共用 13、私有 13），兼有保留和改述仍计一组。合并后六份入口正文沿用其中 23 组，3 组移出入口，另列 2 组新协议，合计 25 组（26 − 3 + 2）。这是概念组数，不是词频；新增模式、阶段和字段并入对应旧组，细则与 C 的定义只作追溯，不凭其单独出现算入口保留。未改的开发入口按 §7 单列边界。下表按 A.3 顺序，裸名为 SKILL.md，C 为 shared/constraints.md。定位给出定义或改述落点；仅能由审阅者找回、正文不能一跳到达的情形列在表后。

#### 共用组

| A.3 术语 | 合并后去向与定义 |
|---|---|
| SSOT | 移出六入口正文。共享约束直接链 C，治理直接链 pipeline/references/realign.md，不再称两套 SSOT。 |
| devdocs、01～05、台账、生成区、tasks.v2/v3、K5 | 保留文档与台账。pipeline:37 释 01～04，C:127–132 区分 05 测试报告，bugfix:48 为缺陷日志。生成区与迁移版本下沉 system-design/references/task-breakdown.md:33–35，K5 留 C:610。 |
| F、REQ、AC、行为型、制品型、带档、可执行、人工、按档义务、CON、US | requirements:13、63–64 释目标、条目、标准及存量只读编号，义务统一到 C:434–446。 |
| M、里程碑、分段、milestones_pending | requirements:68–71 用用户可验证的一段解释 M，登记见 C:472–496；pipeline:73 定义未验证即停，feature:125、bugfix:244 透传。 |
| UT、IT、E2E、Journey、追溯矩阵、变更来源 | verify:21 转 verify/references/case-design.md:5–24、76–111，分别为单元、集成、单条交互、跨条目旅程，提交仅指历史变更。 |
| design_context、D-XX、access_method、component_library、design_ref | requirements:25、83 链 requirements/references/design-context.md 的 schema。任务绑定下沉 system-design/references/task-breakdown.md:29、40。 |
| Task、yaml-summary-v1、summary.details、partial、blockers、next_recommended | 保留。最小握手 C:148–163，返回信封与字段 C:80–120，pipeline:70–74 定义异常处置。 |
| normalized_intent、ceremony、fast / standard / deep、免确认不免交代、unattended、granted_scope | C:164–170 定义交互详略与授权。requirements:48 说快速档，feature:29、48 说交互详略，不与功能深度互推。 |
| workspace_context、inline / shell / linked、代码根、N+1 仓 | C:171 定义上下文，C:387 起列拓扑，bugfix:202 链 workspace-topology/references/protocol.md §6 解释跨仓提交。 |
| review_profile、fast / guarded / audit / move、质量地板、完成门、review_pending、inline、drain | system-design:66 链 C:566–576 四档，质量地板与完成门见 C:578–606。verify:25、28 改称清审，待审出口 C:607–611。inline 在此指当场审查，与仓库模式分开。 |
| S1～S11、S9 Phase 1～3 / 4、embedded-headless、T1/T2、L2 证据、EXT 三态 | 移出六入口正文的开发内部词组。状态字段仍由 verify:28 交回，值域在 C:613–623。执行通道仍归 A.3 所列开发细则，§7 待协调。 |
| 门控标记、FUTURE、Recovery、realign、spec_version | 门控见 C:39–61；FUTURE、Recovery 名称退到 C:186–205、285–324。pipeline:112 直述按产物模板版本回扫，版本协议 C:325–356。 |
| 基线项目、基线态、baseline、adoption_commit、coverage_scope、post-baseline / full | 基线态改称基线项目，feature:36–37 与 bugfix:74–76 定义边界不一致。验收范围和接入提交下沉 verify/references/run-and-accept.md:26。 |

#### 各入口与新增组

| A.3 来源 | 合并后去向与定义 |
|---|---|
| requirements 模式、基线增量补全、设计资产感知、发布合规两级触发 | 初始、增量、背景信息保留，新增设计资产更新，见 requirements:17–27。其余改为补背景、查设计稿和组件库、何时查发布合规，见 :42、52–58、75–83。 |
| requirements 轻量假设挑战、Generator、GWT、needs review、目标 P0/P1/P2 | :44–45 改为三个问题和自检，:131 展开 Given/When/Then 并链质量规则。待确认项在 :91–107，目标优先级由 :64 链模板 :69–71。 |
| system-design L1～L4、边界自查、岔路、M1/M2、ADR-NNN | :41–44 定义架构、模块、接口行为、数据模型并链边界清单。:57–60 说多种走法、模块号、架构决策记录，具体编号留设计模板。 |
| system-design MTE、SOLID+LoD、三态、对抗审查、INS | :50、56–57 改为优化建议、可维护可测试可扩展、SOLID 与迪米特法则及适用/不适用/违反，从三方面审查。入口不再用 INS。 |
| dev-tasks T、TAR、TDD 四层、风险分类器、白色不适用、任务 P0/P1/P2 | system-design:64–68、75 改说任务编号、可测试可验收可审查、测试先行分层；task-breakdown.md:5–23 定义优先级、层次与风险信号，:28 解释不适用。 |
| test-cases 覆盖单位、用例 P0/P1/P2、Generator | verify:21 链 case-design.md:30–32、148–160。改为覆盖要求与确认前自检；用例优先级只有档名。 |
| test-run 全量、按目标、trace、affected、比较基线、分层执行 | 并入 verify:22 运行与验收。run-and-accept.md:5–18 改说按范围跑测试、追溯、受影响测试与分层结果，基线为差异起点。 |
| verify 四维、A 三层、B1～B4、独立行为证据、C1/C2、D1～D5 | :21–26 按六阶段选路，:36–38 映射报告。A 与 D 在 consistency.md:3–105；B1～B3 和独立证据见 run-and-accept.md:24–36，交互实测去编号，B4 只指 IT 断言完备性。C1/C2 见 verify/templates/verify-report.md:177、185。 |
| verify 盲区、评估者调优闭环、问题 P1/P2/P3、Blocker、DoD、verified_commit | :32–36 说追加盲区检查项、阻塞/应修复/备忘，删除调优闭环与 DoD 名称，Blocker 改为阻塞，提交字段见报告模板 :11。 |
| pipeline 六阶段治理、路由播报、治理委托、release_status、schema / health drift、ack、additive / restructuring | :20–30、52–68、82–87 改为场景、三行播报、记忆和拓扑委托、发布状态。版本与健康探针、确认标记在 pipeline/references/realign.md:178–218。增补与重构分类退到回扫细则。 |
| pipeline Sprint Contract、可执行验收契约 | 移出入口。pipeline:95–97 只传编号、映射和放行证据；契约仍由 dev-workflow:99 的 Test Agent 生成。 |
| feature、pipeline Harness 深度、最小可行 Harness、harness_depth、Lite / Standard / Deep、判定表、轻量追溯警告 | 删最小可行 Harness 说法。feature:46–75 定义轻量、完整、深度及判定表，:92 写追溯局限，:114 的 lite / full 表流程；pipeline:143 链三档。 |
| bugfix BUG、简单/复杂、根因诊断门、复现基线、假设清单、证伪轮次、缺陷 P0/P1/P2 | :50–56 定义 BUG，:78–80、236–244 分流，:35–44 定义诊断步骤与两轮停点，:153 严重程度无分档定义。 |
| 新增：task/roles、BA、架构师、开发、QA | C:123–132 按产出和验收方定义，流程判断由 C:228–230 的 confirm/route-proposal 处理。 |
| 新增：ledger/state-writers、定义类、状态类、顶层会话、驱动开发的会话 | C:627–630 定义字段与两类写入者，C:378 说明并行台账会话与工作会话。 |

#### 按 doc-organization 五原则审阅

以下是人工判断。第 7 项已补对应说明，第 9 项部分解决；第 1～6、8 项及第 9 项剩余问题交用户裁定。引言范围（原则 3）未见需要另列的问题。

1. 当前状态（原则 1）：verify:17 在现行选路中保留旧参数名同义词，未区分自然语言别称与旧调用语法的兼容范围。未出现必传参数，不改变 B.4 结论。
2. 编号先定义（原则 2）：system-design:13 先用 02、04，:17 才给出编号对照；pipeline:23 先提 01，完整对照在 :37。
3. 编号先定义（原则 2）：verify:21–24 直接以 01～04 作前置，bugfix:22 先用 05、F、T，:48 才指明缺陷日志。仅凭数字不能区分 05 测试报告与缺陷日志。
4. 唯一定义（原则 4）：feature:36 以有基线且无 01 判断基线项目，bugfix:74 要求同时无 01～04。缺 01 但有 02 时会得出不同结论。
5. 唯一定义（原则 4）：pipeline:100 和 feature/references/full-mode-steps.md:28 都定义 Deep 强制独立审查；后者还追加文档对齐，叠加 pipeline:23 的后置检查，存在重复委托风险。
6. 缺少上下文（原则 5）：verify/references/case-design.md:30 和 bugfix:153 已链验收问题分级以区分语义，但 p-severity-rubric.md:5 明确优先级与问题分级互不映射。用例优先级和缺陷严重度 P0/P1/P2 仍缺各自逐档定义，待用户裁定。
7. requirements:128 已列背景信息 ↔ context，取自原背景模式名，未找到独立摘要样例。
8. 缺少上下文（原则 5）：pipeline:143 的功能档位与 bugfix:282 的复杂度缺交接定义，详见 B.3 发现 5。
9. 一跳可达（原则 5）：verify:28 已直链 ext_review_state 枚举。feature:37 的 F/REQ/AC 到 :82 才释义，仍待裁定。

### B.6 §7 需协调清单（交开发流程会话）

以下路径相对仓根，行号按本次修复后的文件。开发流程自己的用户面参数由开发流程会话收拢。

1. 反向锚点（相对 skills/）。开发侧改标题时同步 verify/SKILL.md:28 → `dev-workflow/references/verification-flow.md#verify---review-drain-集中清审`、verify/references/run-and-accept.md:11 → `dev-workflow/SKILL.md#全量测试验证约束`、shared/constraints.md:629 → `dev-workflow/SKILL.md#任务台账流程状态的唯一载体`。
2. 按设计稿 §4，受影响测试规则以 verify/references/run-and-accept.md 为真源。合并时去掉 :11 对开发侧的反链，dev-workflow 删原文改链此处，避免循环引用。
3. dev-workflow/SKILL.md 整文件 35557 字节，超 24000 字节上限，由开发流程会话把细节下沉到 references/。
4. 本分支须与开发流程分支一起合并，不可单独先进 main。开发侧尚有 25 条告警（含 references/auto-mode.md:39、references/inline-entry.md:19 两处死链），仍调用已删 skill。合并点复跑 B.4 扫描和健康检查。

- `skills/dev-flow/SKILL.md:177` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/CLAUDE.md:5` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/CLAUDE.md:9` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/CLAUDE.md:35` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:3` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/SKILL.md:41` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/SKILL.md:46` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/SKILL.md:56` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:85` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/SKILL.md:103` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:120` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/SKILL.md:147` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/SKILL.md:180` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:181` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:184` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/SKILL.md:211` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:212` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:217` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/SKILL.md:220` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/SKILL.md:231` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:249` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:262` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/SKILL.md:263` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/SKILL.md:324` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/SKILL.md:325` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/SKILL.md:326` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/SKILL.md:328` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:329` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/SKILL.md:388` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:389` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:390` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:391` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:392` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:393` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:394` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:396` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:397` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/SKILL.md:398` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/SKILL.md:407` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/auto-mode.md:39` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/references/auto-mode.md:81` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/auto-mode.md:109` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/execution-flow.md:30` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/execution-flow.md:41` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/execution-flow.md:68` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/execution-flow.md:69` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/execution-flow.md:70` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/execution-flow.md:130` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/execution-flow.md:164` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/execution-flow.md:165` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/execution-flow.md:169` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/execution-flow.md:176` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/execution-flow.md:185` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/execution-flow.md:192` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/execution-flow.md:194` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/executor-mode.md:34` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/executor-mode.md:49` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/inline-entry.md:19` 改链 system-design/references/task-breakdown.md#写入与增量更新。
- `skills/dev-workflow/references/inline-entry.md:54` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/references/inline-entry.md:86` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/inline-entry.md:109` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/realign.md:51` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/realign.md:52` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/task-orchestration.md:37` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/task-orchestration.md:84` 握手 task 写 verify（开发就绪）。
- `skills/dev-workflow/references/task-orchestration.md:128` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/task-orchestration.md:133` 改用 system-design（拆任务），见 system-design/references/task-breakdown.md。
- `skills/dev-workflow/references/task-orchestration.md:165` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/task-orchestration.md:176` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/task-orchestration.md:228` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/task-orchestration.md:230` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/task-orchestration.md:250` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/task-orchestration.md:297` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/task-orchestration.md:301` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/task-orchestration.md:302` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/task-orchestration.md:344` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/task-orchestration.md:345` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/task-orchestration.md:346` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/task-orchestration.md:359` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/task-orchestration.md:418` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/task-orchestration.md:428` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/task-orchestration.md:446` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/task-orchestration.md:464` 开发按 verify/references/run-and-accept.md 自行执行受影响测试或全量追溯，保留回退与待补验语义，不派 QA。
- `skills/dev-workflow/references/task-orchestration.md:610` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/ui-quality-checklist.md:8` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/ui-quality-checklist.md:12` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/ui-quality-checklist.md:74` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/ui-quality-checklist.md:84` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/ui-quality-checklist.md:89` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/ui-quality-checklist.md:90` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/verification-flow.md:25` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/verification-flow.md:27` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/verification-flow.md:104` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/verification-flow.md:160` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/verification-flow.md:177` 改为 verify（运行与验收），握手 task 注明实现或 UI 范围，保留档位与执行者分工，实测写明截图或交互证据。
- `skills/dev-workflow/references/verification-flow.md:299` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/verification-flow.md:339` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/verification-flow.md:357` 改用 verify（清审），结论交驱动会话落账。
- `skills/dev-workflow/references/verification-flow.md:436` 状态写入链 ledger/state-writers，由驱动会话按本批权限处理，Test / Impl 不写，保留 CLI。
- `skills/dev-workflow/references/verification-flow.md:469` 改用 verify（清审），结论交驱动会话落账。
