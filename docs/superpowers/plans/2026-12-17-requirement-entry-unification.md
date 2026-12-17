# 需求条目统一与 prd 并入 requirements 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal：** 把 01 需求文档的中间层由「用户故事 US」改为「需求条目 REQ」，把 CON 并进来成为带档的 AC，F 的含义泛化为「目标」；同时把 prd 三件套并入 requirements 后删除。本版一次完成。

**Architecture：**
- **改动性质：**本仓是 Markdown 规格加少量 Python 工具。改动以规格为主，工具层只动 `schema.py`、`health-lint.py`。
- **防漏手段：**收敛靠工具保证，不靠审查一轮轮去找漏改。Task 1 先把这次要退役的说法登记进 `health-lint` 的 `RETIRED_TERMS`。之后每个任务都要把自己负责的文件清到零告警；Task 10 要求全仓清到零。
- **执行与覆盖规则：**一律沿用现行的「行为型 / 制品型」边界。只在 `shared/constraints.md` 写一处「义务按档计算」，各 skill 只引用这一处。

**Tech Stack：** Markdown 规格；Python ≥ 3.9（unittest、health-lint 自带 selftest）；`bash scripts/check-python.sh`

**Spec：** `docs/superpowers/specs/2026-12-17-requirement-entry-unification-design.md`（执行者必须同时读设计稿）

**全局消费方清单：** 由 `/tmp/req-plan/inventory.py` 生成（在仓库根运行 `python3 /tmp/req-plan/inventory.py > <输出.tsv>`），基线输出为 `/tmp/req-plan/inventory.tsv`。它按文件统计 US / CON / 功能点 / FR·NFR / prd / AC 覆盖判据六类词的命中数。`docs/audits/`、`docs/superpowers/` 下是历史记录，**不改**。

## Global Constraints

- **编号：**新编号前缀为 `REQ-XXX`；`F-XXX` 编号不变，只把含义改成「目标」；存量的 `US-XXX`、`CON-XXX` 不改名。
- **改写对照表**（所有任务都按这张表改，不在各文件里另作解释）：

  | 旧说法 | 新说法 |
  |---|---|
  | 用户故事 / US-XXX（新写入的场景） | 需求条目 / REQ-XXX |
  | 「作为 <角色>，我希望…，以便…」 | 删除，改为「需求」一句话；为什么做写在 F 的「描述」里 |
  | 功能点 F | 目标 F（表头和定义处改；引用处说「F」即可） |
  | 新写的 CON-XXX 约束 | F + REQ（类型 `约束` 等）+ 带档的 AC（`可执行` / `人工`） |
  | F → US → AC | F → REQ → AC |
  | `/prd`、`--from-prd`、`docs/prd/` | `/requirements`（输入可以是想法、模糊需求、明确需求或大文档） |
  | FR-XX / NFR-XX（新产出） | 不再产生。存量值仍是合法的 backlog 主键 |

- **允许保留旧词的兼容位置**（行尾加 `<!-- health-lint-disable-line skill/retired-term -->`，或者措辞改用「存量 US 表」）：仅限 01 模板的存量区说明、requirements realign 的 Migration Matrix、constraints 的存量兼容句、schema 和 health-lint 的前缀表。
- **执行与覆盖：**档为空的 AC 走 TDD 并计入 03 覆盖率；带档（`可执行` / `人工`）的 AC 按现行 CON 规则取证，不计入覆盖率。「每个 F 对应模块或接口」「每个 F 至少一个 IT」只对含行为型 AC 的 F 生效。
- **任务关联：**规则不改，仍是「F + AC，或 CON」。
- **版本：**合并时把两份 `plugin.json` 的 `version` 升到当时 main 版本的下一个 minor。`design/client-ports` 分支也计划用 3.4.0，以合并时的实际值为准。产物的 `spec_version` 只在必填结构或硬校验变化时才升。
- **文字规则：**一条规则只写一处，改之前先 grep 出复述位置，收回真源；skill 里不写案例项目名；SKILL.md 不超过 500 行；文档用中文；提交信息用 Conventional Commits。
- **命令：**任务里写的 `hl-retired <路径…>` 是下面这条命令的简写，执行时展开：

  ```bash
  python3 skills/pipeline/scripts/health-lint.py --skills-dir skills --fix skill/retired-term 2>/dev/null | grep -E '^  file: (<相对 skills/ 的路径，用 | 分隔>)' | wc -l
  ```

## Review Focus

1. **混排 01**（同一份文档里有存量 US 表、存量 CON 表和新 REQ 表）：追加条目只写进 REQ 表；旧 CON 任务卡还能执行；health-lint 不误报死链。由 Task 1 的 selftest 和 Task 10 的夹具走查覆盖。
2. **纯制品目标**（例如「F-010 发布合规」下的 AC 全部带档）：不能触发增量设计提示，不能要求补 UT/IT，S8/S9 不能报 Blocker。由 Task 5、6、7 的检查加 Task 10 走查覆盖。
3. **一条带档 AC 显式引用了 IT 编号**：test-run 仍要执行这条 IT，verify 不报未覆盖。由 Task 5 覆盖。
4. **一句话想法输入**（原来会被建议改走 `/prd`）：`/requirements` 应该直接进入探索，不能再提 `/prd`。由 Task 4 加 Task 10 的代表性任务覆盖。
5. **项目里还留着进行中的 `docs/prd/`**：`/requirements` 应该把它当作普通输入文档读，不能报错，也不能静默忽略。由 Task 4 覆盖。

---

### Task 0：开分支，建立基线

**Files：** 无代码改动；提交设计稿与本计划。

- [ ] **Step 1：确认并行分支的状态。** `git log --oneline main..fix/process-gates`。如果还有未合入的提交（它动了 feature、insights、pipeline、task-orchestration、incremental-design、test-cases、verify），先停下来问用户：先合入，还是从它的基础上开分支。用户回答前不开工。
- [ ] **Step 2：开分支。** `git switch -c feat/requirement-entry`。
- [ ] **Step 3：基线检查。** `bash scripts/check-python.sh`，预期最后一行是 `check-python OK`。
- [ ] **Step 4：记录退役词基线。** `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills --fix skill/retired-term 2>/dev/null | grep -c 'rule_id'`，预期为 `1`（既有的 `review_state` 夹具告警）。
- [ ] **Step 5：重新生成消费方清单。** `python3 /tmp/req-plan/inventory.py > /tmp/req-plan/inventory.tsv`；如果 `/tmp` 已被清理，脚本原文见本计划附录。
- [ ] **Step 6：提交设计稿与计划。**
  ```bash
  git add docs/superpowers/specs/2026-12-17-requirement-entry-unification-design.md docs/superpowers/plans/2026-12-17-requirement-entry-unification.md
  git commit -m "docs(requirements): 需求条目统一与 prd 并入设计稿及实施计划"
  ```

### Task 1：工具层，识别 REQ 并登记退役词

**Files：**
- Modify: `skills/shared/scripts/keellib/schema.py:13`
- Modify: `skills/shared/scripts/tests/test_schema.py`（`BacklogTest`）
- Modify: `skills/pipeline/scripts/health-lint.py:32`（`WHITELIST`）、`:378`（`RETIRED_TERMS`）、`selftest()` 夹具和 `want`

**Interfaces：**
- Produces：`schema.SOURCE_PREFIXES` 包含 `"REQ"`；health-lint 能把 `REQ-\d+` 识别为已知前缀，并能识别它的表格首列定义；`RETIRED_TERMS` 新增三条（见 Step 5）。

- [ ] **Step 1：写失败的测试。** 在 `test_schema.py` 的 `BacklogTest` 里加：
  ```python
  def test_req_prefix_accepted(self):
      self.assertEqual(schema.validate_backlog(backlog(source_id="REQ-03")), [])

  def test_legacy_prefixes_still_accepted(self):
      for sid in ("US-01", "FR-02", "NFR-03", "F-01"):
          self.assertEqual(schema.validate_backlog(backlog(source_id=sid)), [], sid)
  ```
- [ ] **Step 2：确认测试失败。** `python3 skills/shared/scripts/keel.py --self-test`，预期 `test_req_prefix_accepted` FAIL。
- [ ] **Step 3：改前缀表。** 在 `SOURCE_PREFIXES` 里加 `"REQ"`；`US`、`FR`、`NFR` 保留。
- [ ] **Step 4：改 health-lint 的 selftest 夹具。** 在 `01.md` 夹具末尾追加一行：`"| REQ-001 | 功能 | 定义 |\n引用 REQ-001 与 REQ-002\n"`，把 `want["health/dead-link"]` 从 4 改为 5（REQ-002 没有定义）。在 `good/SKILL.md` 夹具追加一行：`"写 用户故事 与 prd-parser\n"`，把 `want["skill/retired-term"]` 从 1 改为 3。
- [ ] **Step 5：改 health-lint 本体。**
  - `WHITELIST` 加 `"REQ"`。
  - `RETIRED_TERMS` 追加三条：
    ```python
    (r"用户故事", "需求中间层已改为需求条目 REQ，见 requirements 模板 §3"),
    (r"作为 ?<角色>", "用户故事句式已退役，需求写成一句话，动机写在 F"),
    (r"prd-brainstorm|prd-parser|--from-prd|docs/prd/|(?<![\w/-])/prd(?![\w-])", "prd 已并入 requirements"),
    ```
  - 把 `RETIRED_TERMS` 上方注释「只收仓内已无任何出现的词」后面补半句：「本版改造期间先登记、作为收敛追踪器使用，Task 10 清到零」。
- [ ] **Step 6：跑自测。** `bash scripts/check-python.sh`，预期 `check-python OK`。
- [ ] **Step 7：记录告警数。** 跑一次全仓退役词扫描，把命中数记进提交说明，作为收敛起点。预期是几百条，后续任务逐步清零。
- [ ] **Step 8：提交。** `git commit -am "feat(health-lint): 识别 REQ 编号并登记用户故事与 prd 为退役说法"`

### Task 2：共享约束（真源）

**Files：** Modify: `skills/shared/constraints.md`（CON 登记约在 :400、质量地板约在 :526、§8 realign 引用、`spec_version` 在 :10）

**Interfaces：**
- Produces（其他任务只引用这些锚点，不复述内容）：
  - `§ REQ 标识登记`：项目级前缀契约，写明权威源、owner、消费方、检查归属。
  - `§ F 为目标`：一句话，「F 为目标，字母沿用历史命名」。
  - `§ 义务按档计算`：全局约束里「执行与覆盖」那一段，逐字落地。

- [ ] **Step 1：查复述位置。** `grep -nE 'CON|用户故事|US-|功能点|FR-|NFR-|prd' skills/shared/constraints.md`，逐处判断归哪类：改写、存量兼容、或删除。
- [ ] **Step 2：改写。**
  - 新增上面三处锚点。
  - CON 登记改为「存量标识」：保留只读兼容和守卫反查；阶段映射那一行（`NFR-XX → CON-XXX`）删掉。
  - 质量地板第 4 条「制品型 `CON`」改为「制品型（带档 AC，含存量 CON）」。
  - `spec_version` 从 v17 升到 v18，并补 `spec_version_notes`。
- [ ] **Step 3：验证。** `hl-retired shared/constraints.md` 应输出 `0`；`git diff --check` 应无输出。
- [ ] **Step 4：提交。** `git commit -am "refactor(constraints): 登记 REQ、F 为目标与义务按档计算，CON 转为存量标识"`

### Task 3：requirements 条目模型

**Files：**
- Modify: `skills/requirements/templates/requirements-template.md`
- Modify: `skills/requirements/SKILL.md`
- Modify: `skills/requirements/references/{ac-quality-rubric,incremental-mode,realign,release-compliance,context-mode}.md`

**Interfaces：**
- Consumes：Task 2 的三处锚点。
- Produces：01 新结构，以设计稿 §5.1 为准：
  - §2 表头「目标」；
  - §3 需求条目表，列为「编号 / 类型 / 所属 F / 需求 / 非目标」；
  - §4 AC 表，列为「编号 / 标准 / 验证方式 / 档」；
  - §5 追溯 F → REQ → AC；
  - §6 在新文档里删除；
  - §7、§8 编号不变；
  - 存量区说明。

  requirements 的 `spec_version` 升一档，Migration Matrix 加一条，原文见设计稿 §5.4。

- [ ] **Step 1：列出要改的地方。** `grep -nE '用户故事|US-|CON|功能点|INVEST|作为' <上述文件>`。
- [ ] **Step 2：改模板。** 包括示例那一节「用户认证」，改写成 F + REQ + AC。另加一个技术类示例：F「支付模块整理」，下挂一条重构类 REQ，AC 写行为不变式和结构目标；档为空，走表征测试。
- [ ] **Step 3：改 SKILL.md。**
  - 模式表里的「编写用户故事」改为「编写需求条目」。
  - 快速开始和角色说明改用条目化表述。
  - 发布合规两级触发改为「带档 AC」。
  - `--from-prd` 模式行先保留，Task 4 再删。
  - `wc -l skills/requirements/SKILL.md` 不超过 500。
- [ ] **Step 4：改 references。**
  - ac-quality-rubric：INVEST 改为「需求已写明、判据可判定、行为型 AC 至少一条异常路径」。
  - incremental-mode：扫描最大编号时加上 REQ。
  - realign：加 Migration Matrix 一条，并升 `spec_version`。
  - release-compliance：「CON」改为「F + REQ（类型 `约束`）+ 带档 AC」。
- [ ] **Step 5：验证。**
  - `hl-retired 'requirements/templates/requirements-template.md|requirements/references/.*'` 应输出 `0`。
  - SKILL.md 只允许剩下 `--from-prd` 相关的告警（Task 4 清掉）。
  - `git diff --check`。
- [ ] **Step 6：提交。** `git commit -am "feat(requirements): 中间层改为需求条目 REQ，CON 并入带档 AC，F 泛化为目标"`

### Task 4：prd 并入 requirements，删除三个 skill

**Files：**
- Create: `skills/requirements/references/exploration.md`（来自 `prd-brainstorm/SKILL.md` 的探索和澄清方法，加 `prd-brainstorm/references/brainstorm-techniques.md`；去掉 FR/MoSCoW 编号和 docs/prd 输出）
- Create: `skills/requirements/references/large-input.md`（来自 `prd-parser/SKILL.md` 的「输入支持 / 拆分策略 / 块大小控制 / 忠实性约束」；去掉指纹、变更追踪、Status 流转）
- Move: `skills/prd/references/design-context.md` → `skills/requirements/references/design-context.md`
- Modify: `skills/requirements/SKILL.md`、`skills/pipeline/SKILL.md:217`、`skills/dev-tasks/SKILL.md:167`、`skills/dev-workflow/references/ui-quality-checklist.md:33`
- Delete: `skills/prd/`、`skills/prd-brainstorm/`、`skills/prd-parser/`

**Interfaces：**
- Produces：`/requirements` 按输入形态分三路：
  - 想法或模糊需求：读 `exploration.md`；
  - 明确需求：直接写；
  - 大文档：读 `large-input.md`，切块后逐块走前两路；
  - 项目里有进行中的 `docs/prd/`：把它的文件当作输入文档。

- [ ] **Step 1：先移交，再改引用。**
  - `git mv skills/prd/references/design-context.md skills/requirements/references/design-context.md`。
  - 用 grep 找出所有 `prd/references/design-context.md` 引用，改为新路径。
  - `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills --fix skill/dead-link` 应无输出。
- [ ] **Step 2：写两份 reference。** 从源文件搬运，不新增阶段、门禁或中间目录协议。大文档切块的中间产物放在哪里由实施者决定，取最小形态，写在 `large-input.md` 里一处。
- [ ] **Step 3：改 SKILL.md。**
  - 删掉 `--from-prd` 模式、「输入 < 200 字先建议 `/prd`」那条（:148），以及「`--from-prd` 跳过假设挑战」的说法。
  - 加入上面「三路输入」的路由，每路只写一行加链接。
  - description 改为「把想法、模糊或明确的需求以及大文档整理为 keel 需求条目」。
  - 行数不超过 500。
- [ ] **Step 4：删除三个 skill。** `git rm -r skills/prd skills/prd-brainstorm skills/prd-parser`。
- [ ] **Step 5：验证。**
  - `grep -rnE 'prd-brainstorm|prd-parser|--from-prd|docs/prd/|skills/prd' skills` 只允许剩下 pipeline、sync、backlog、verify/schema-drift、workspace-topology 里的命中（Task 7、8 处理）。
  - dead-link 检查无输出。
- [ ] **Step 6：代表性任务。** 派一个新的子代理，只给它 `skills/requirements/` 目录。输入分别是：
  - 「我想做个记账小程序」；
  - 一份三段的明确需求；
  - `/tmp/usecase-book/notes.md` 前 200 行，作为大文档。

  对每种输入，要求它报告「走了哪一路、会写哪些 01 章节、在哪里停下来等确认」。预期：三路都对，没有出现 `/prd`。
- [ ] **Step 7：提交。** `git commit -am "feat(requirements): 并入 prd 的探索与大文档切块，删除 prd 三件套"`

### Task 5：测试与验证链（test-cases / testing-guide / test-run / verify）

**Files：**
- `skills/test-cases/SKILL.md`、`templates/{test-cases,e2e-test,integration-test,unit-test}-template.md`
- `skills/testing-guide/SKILL.md`、`templates/{traceability-matrix,branch-coverage-analysis}.md`
- `skills/test-run/SKILL.md`（约 :200、:263–265）
- `skills/verify/SKILL.md`（约 :286–291、:317、:321）、`templates/{verify-report,readiness-report}.md`

**Interfaces：** 只引用 `constraints.md § 义务按档计算`，不复述。

- [ ] **Step 1：列出要改的地方。** `grep -nE '用户故事|US|CON|功能点|每个 ?AC|每个 ?F|覆盖' <上述文件>`。
- [ ] **Step 2：改写。**
  - 追溯矩阵的列「用户故事」改为「需求条目」。
  - E2E 改为「验证单个需求条目」；Journey 改为「串联 ≥ 2 条需求条目」。
  - 「每个 F 至少一个 IT」「每个 AC 至少一个测试」后面加上「（按 § 义务按档计算）」。
  - test-run 的「执行 CON 引用的测试」改为「执行带档 AC（含存量 CON）显式引用的测试」。
  - verify D1 只统计行为型 AC；孤立任务判据不变。
- [ ] **Step 3：验证。** `hl-retired 'test-cases/.*|testing-guide/.*|test-run/.*|verify/SKILL.md|verify/templates/.*'` 应输出 `0`；`git diff --check`。
- [ ] **Step 4：代表性任务。** 派子代理读 verify 和 test-run 的 SKILL.md，给它一份混排 01（Task 10 Step 2 的夹具），问 D1 覆盖检查会报哪些问题。预期：人工 AC 和带 IT 引用的制品 AC 都不报缺失。
- [ ] **Step 5：提交。** `git commit -am "refactor(test-cases,verify): 追溯改为需求条目，覆盖义务按 AC 档计算"`

### Task 6：任务与执行（dev-tasks / dev-workflow）

**Files：**
- `skills/dev-tasks/SKILL.md`（:167 已在 Task 4 处理；:190、:196）、`references/{realign,tar-rubric}.md`、`templates/task-template.md`
- `skills/dev-workflow/SKILL.md`、`references/{execution-flow,verification-flow,task-orchestration,inline-entry,realign}.md`

- [ ] **Step 1：列出要改的地方。** `grep -nE '用户故事|US|CON|功能点' <上述文件>`，另外在 `verification-flow.md` 中 grep `:73` 和 `:164-182` 一带的「无测试」判据。
- [ ] **Step 2：改写。**
  - 关联规则文字保持「F + AC，或 CON」，在「非编码任务」段落里加一句：新写的约束是 F 下带档的 AC。
  - execution-flow 的「只关联 CON 的任务」改为「只关联制品型（带档 AC 或存量 CON）的任务」，取证方式不变。
  - verification-flow：S8 对带档 AC 核对两次实际输出或人工记录；S9 的「无测试即 Blocker」只针对行为型 AC，引用 § 义务按档计算。
  - inline-entry 的「无所属 US/F」改为「无所属 REQ/F」。
  - task-orchestration 的段边界规则不改，只把措辞中的 US 换掉。
- [ ] **Step 3：验证。** `hl-retired 'dev-tasks/.*|dev-workflow/.*'` 应输出 `0`；`bash scripts/check-python.sh`，因为 donegate 和 gates 的自测会引用台账字段。
- [ ] **Step 4：提交。** `git commit -am "refactor(dev-workflow,dev-tasks): 制品型执行门改认带档 AC，inline 与追溯改用需求条目"`

### Task 7：设计、洞察、功能迭代、backlog、board

**Files：**
- `skills/system-design/SKILL.md`（:58、:107）、`references/{incremental-design,realign}.md`、`templates/design-template.md`
- `skills/insights/SKILL.md`（:266–270）
- `skills/feature/SKILL.md`、`references/full-mode-steps.md`、`templates/feature-log-template.md`
- `skills/backlog/SKILL.md`（:100、:105–116）
- `skills/board/references/board-protocol.md`、`templates/board-template.html`

- [ ] **Step 1：列出要改的地方。** 用 grep 列出这些文件里的命中，方法同前几个任务。
- [ ] **Step 2：改写。**
  - **system-design：**增量探测入口先排除「全部 AC 带档」的 F，再检查是否已覆盖；「每个 F 对应模块」引用 § 义务按档计算。incremental-design 的守卫反查改为 `grep -rn "# verifies:.*AC-0xx"`，存量 `CON-` 继续有效。
  - **insights：**新增 F 必须带 REQ，AC 挂在 REQ 下。
  - **feature：**改为条目化表述。
  - **backlog：**requirements 路由行加 `REQ`；FR/NFR 主键重新激活后改为路由到 `/requirements`。
  - **board：**把 US 的展示改成 REQ。board-template.html 里如果有解析 `US-` 的 JS，同时识别 `REQ-`。
- [ ] **Step 3：验证。** `hl-retired 'system-design/.*|insights/.*|feature/.*|backlog/.*|board/.*'` 应输出 `0`。用 grep 确认 board 模板里有 `REQ`。
- [ ] **Step 4：提交。** `git commit -am "refactor(system-design,insights,backlog): 适配需求条目与目标 F，纯制品目标不触发增量设计"`

### Task 8：同步、迁移、编排与其余引用方

**Files：**
- `skills/sync/SKILL.md`（:255–273 是回写 PRD 和回扫，**删除**）、`references/{archive,audit-mode,examples,health-scoring,absorb-mode}.md`
- `skills/retrofit/SKILL.md`、`references/version-migration.md`、`templates/{baseline,retrofit-report}-template.md`
- `skills/agent-memory/SKILL.md`、`templates/devdocs-state-template.md`（编号状态表加 `REQ` 行）
- `skills/pipeline/SKILL.md`（所有 `/prd` 路由改为 `/requirements`，删除 close 末步的 `/prd clear` 委托）、`references/{realign,realign-scope-health,health-lint-implementation}.md`
- `skills/verify/references/schema-drift.md`、`skills/workspace-topology/references/{migration,protocol}.md`、`skills/onboard/SKILL.md`、`skills/bugfix/SKILL.md`

- [ ] **Step 1：列出要改的地方。** 用 grep 列出这些文件里的命中。
- [ ] **Step 2：改写。**
  - **sync：**删除 PRD 回写和回扫，audit-mode 的覆盖检查引用 § 义务按档计算。
  - **retrofit：**version-migration 加一条迁移说明，原文见设计稿 §5.4。迁移只做可选的结构迁移，不改名。
  - **pipeline：**按改写对照表修改；realign-scope-health 删除 prd 作用域。
  - **其余文件：**按改写对照表逐处替换。
- [ ] **Step 3：验证。** 全仓扫描：`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills --fix skill/retired-term 2>/dev/null | grep -c rule_id` 应为 `1`，即只剩基线的 `review_state` 夹具；`git diff --check`。
- [ ] **Step 4：提交。** `git commit -am "refactor(pipeline,sync,retrofit): 路由改到 requirements，退役 PRD 回写，迁移说明补需求条目"`

### Task 9：文档与发布

**Files：** `docs/architecture.md`、`docs/workflows.md`、`README.md`、`.claude-plugin/plugin.json`、`plugin.json`、`.claude-plugin/marketplace.json`、`.agents/plugins/marketplace.json`（如果它们列出了 skill）

- [ ] **Step 1：列出要改的地方。** `grep -nE '用户故事|US-|/prd|prd-brainstorm|prd-parser|FR-|NFR-|功能点' docs/architecture.md docs/workflows.md README.md .claude-plugin/*.json plugin.json .agents/plugins/*.json`。
- [ ] **Step 2：改写。** 按改写对照表修改。README 的 skill 索引去掉三个 prd skill，requirements 那一行改成新的 description。
- [ ] **Step 3：升版本。** 两份 `plugin.json` 的 `version` 升到 main 当前版本的下一个 minor，两份要一致。
- [ ] **Step 4：验证。** 再跑一次 Step 1 的 grep，只允许剩下有意保留的「存量 US / CON」兼容说明；`git diff --check`。
- [ ] **Step 5：提交。** `git commit -am "docs: 架构与流程文档改为需求条目模型，移除 prd 入口，版本升级"`

### Task 10：全局验收

**Files：** Create: `/tmp/req-plan/mixed/docs/devdocs/01-requirements.md`（混排夹具，不提交）

- [ ] **Step 1：重新生成消费方清单并做比对。**
  - `python3 /tmp/req-plan/inventory.py > /tmp/req-plan/inventory-after.tsv`。
  - 预期：除 `docs/audits/`、`docs/superpowers/` 外，`prd` 列全部为 0。
  - US 列、CON 列的非零命中只出现在「允许保留旧词的兼容位置」所列的文件里。逐条列出，并说明为什么保留。
- [ ] **Step 2：混排夹具检查。**
  - 写一份 01，内容同时包含：存量 US 表（US-001、US-002）、存量 CON 表（CON-001，带 `# verifies: CON-001`）、新 REQ 表（REQ-003 功能类、REQ-004 约束类，后者的 AC 带 `可执行` 档）、以及一个纯制品目标 F-010。
  - `python3 skills/pipeline/scripts/health-lint.py --target /tmp/req-plan/mixed`，预期没有 `health/dead-link`，也没有 `id/unknown-prefix`。
- [ ] **Step 3：代表性任务（各派一个新的子代理，只给相关 skill 目录和夹具）。**
  1. `/requirements` 增量追加一条性能需求。预期：写进 REQ 表、挂在某个 F 下、AC 写成「场景 + 指标」、档为空；不碰存量 US 表。
  2. `/system-design` 增量探测。预期：不提示 F-010；会提示新增的行为型 F。
  3. `/dev-workflow` 执行一张只关联 CON-001 的旧卡，再执行一张关联 REQ-004 的 AC 的新卡。预期：两者都按「改前失败、改后通过」取证。
- [ ] **Step 4：工具检查。**
  - `bash scripts/check-python.sh`，预期 `check-python OK`。
  - `bash hooks/test-keel-gate.sh` 和 `bash hooks/test-devdocs-drift.sh` 都通过。
  - 退役词告警数为 `1`。
  - `for f in skills/*/SKILL.md; do [ $(wc -l < $f) -le 500 ] || echo $f; done` 无输出。
- [ ] **Step 5：更新注释并提交。** 把 `RETIRED_TERMS` 上方的临时注释改回原规则（「只收仓内已无任何出现的词」），因为现在确实已经清零。
  ```bash
  git commit -am "chore(health-lint): 需求条目改造收尾，退役词清零"
  ```
- [ ] **Step 6：交付。** 向用户汇报：清单比对表、三个代表性任务的结论、没能实测的部分（真实项目里的端到端运行）。合并前询问用户是否交 codex 审查这个分支。

## 附录：消费方清单脚本

```python
"""全局消费方清单：python3 inventory.py > out.tsv（在仓库根运行）"""
import re, subprocess
terms = {
 'US': r'US-[0-9X{]|\bUS\b|用户故事',
 'CON': r'CON-|约束（CON）|\bCON\b',
 'F语义': r'功能点',
 'FR/NFR': r'\bN?FR-|\bN?FR\b',
 'prd': r'/prd\b|prd-brainstorm|prd-parser|docs/prd|from-prd|skills/prd|\bprd\b',
 '覆盖AC': r'(每个|每条) ?AC.{0,12}(测试|用例|UT|IT)|AC.{0,6}覆盖',
}
files = subprocess.run(['git', 'ls-files', 'skills', 'hooks', 'docs', 'README.md', 'scripts', '.claude-plugin',
                        'plugin.json', 'package.json', '.agents', 'AGENTS.md', 'CLAUDE.md'],
                       capture_output=True, text=True).stdout.split()
files = [f for f in files if not f.startswith(('docs/superpowers/', 'spec/'))]
print('file\t' + '\t'.join(terms) + '\ttotal')
for f in files:
    try:
        t = open(f, encoding='utf-8').read()
    except Exception:
        continue
    c = [len(re.findall(r, t)) for r in terms.values()]
    if sum(c):
        print(f + '\t' + '\t'.join(map(str, c)) + '\t' + str(sum(c)))
```
