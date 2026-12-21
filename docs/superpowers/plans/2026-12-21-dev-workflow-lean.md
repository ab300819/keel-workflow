# dev-workflow 精简实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** dev-workflow 改为「一卡一上下文 + 按 F 集中审查 + 异种模型外审」，TDD 顺序由完成门保证，SKILL.md 正文压到 24KB 以内。

**Architecture:** 先改工具（keellib 完成门、schema、`task add --batch`、`task diff`），再改共享层 constraints.md，最后改 dev-workflow 及上下游 skill 的规格，让规格引用的命令都已存在。规格只写流程：做卡步骤、登记命令、何时审、何时停、何时问用户；工具已查的不复述。

**Tech Stack:** Python ≥ 3.9（keellib，unittest），Markdown 规格；验证用 `bash scripts/check-python.sh`、`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`、`rg`、`git diff --check`。

**Spec:** `docs/superpowers/specs/2026-12-21-dev-workflow-lean-design.md`（下称「设计稿」，执行者必须通读；节号如 §4.1 指设计稿）

## Global Constraints

- 工作目录只用 worktree `/Users/mason/.paseo/worktrees/1hpcbw3p/dev-flow-opt`，分支 `refactor/dev-flow-opt`。⛔ 不在主仓库 `/Users/mason/Projects/skills/keel-workflow` 改。
- ⛔ 不升 `.claude-plugin/plugin.json`、根 `plugin.json` 的 `version`；⛔ 不 push、不合并 main。
- ⛔ 不改 `skills/dev-flow/**`（用户定：本轮不动，下一轮与 dev-workflow 共用单卡流程）。
- ⛔ 不改 devdocs 文件名与协议值（`04-dev-tasks.md`、`source` 默认值 `"dev-tasks"`、`devdocs_id`），不改 `docs/audits/**` 与已有设计稿。
- **需协调**（归并行化会话 feat/parallel-dev）：`skills/shared/scripts/keel.py`、`skills/shared/scripts/keellib/**`、`skills/shared/scripts/tests/**`、`skills/dev-workflow/references/executor-mode.md`。动手前跑 `git -C /Users/mason/Projects/skills/keel-workflow diff main...feat/parallel-dev --stat -- skills/shared/scripts skills/dev-workflow/references/executor-mode.md`，有改动先停下报告，⛔ 不自行合并对方改动。
- 一条规则只写一处：改规则前 `rg` 它的复述，收回真源再删副本。
- SKILL.md ≤ 500 行、正文 ≤ 24000 字节；dev-workflow 目标 ≤ 20KB。
- 删文件用 `git rm`；删掉的规则，依据写进提交说明（设计稿 §6 的条目编号或行号）。
- 改 `*.py` 后跑 `bash scripts/check-python.sh`。
- 提交用 Conventional Commits，中文描述，结尾 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。
- 行号是设计稿成稿时（main 299338b + 63f1e02）的位置，施工时以内容为准重新定位。

## Review Focus

1. **其他入口把无测试的卡标完成被新门拦住**：文档卡、配置卡、旧卡 `task set --status 已完成` 会被拒。用户预期报错里直接给出路（`--test-exempt-reason`）。Task 1 的拒绝测试断言报错含 `--test-exempt-reason`。
2. **`task diff` 混入别组或漏掉跨仓提交**：组内卡的提交分在多个代码根时，材料必须全；夹在中间的别组提交不能进。Task 1 的 `test_diff_group_excludes_other_group_and_integration` 用两张不同组的卡交错提交来测。
3. **单卡调用后组没齐，卡停在 review_pending 没人告诉用户**：用户只做了一张卡，预期看到「组 F-x 还有 N 张未提交，组齐后审」。Task 3 的摘要字段加这一项，Task 10 走查单卡时核对。
4. **旧项目升级后旧 `batch` 值（drain 批次号、`migrated-v3`）把无关卡归成一组审**：Task 6 的 realign 迁移条目要求改写；Task 10 走查一个含旧 review_pending 卡的台账。
5. **audit 卡在组里等外审，外审方全不可用**：用户预期 `EXT_BLOCKED` 后停下问，而不是退回同模型审或卡永远挂着。Task 7 的选择规则写明，Task 10 走查一次。

---

### Task 1: 工具：完成门、审查组、组审查材料（需协调）

**Files:**
- Modify: `skills/shared/scripts/keellib/schema.py`（`PENDING_REASONS`、`TEXT_CAPS`、`_TASK_DEFAULTS`、`validate_task` 的文本字段循环、字段说明 :170-185）
- Modify: `skills/shared/scripts/keellib/tasks.py`（`SET_FIELDS`、`add`、新增 `group_diff`）
- Modify: `skills/shared/scripts/keellib/donegate.py`（`check` 开头）
- Modify: `skills/shared/scripts/keel.py`（`task add` 增 `--batch`；新子命令 `task diff`；`cmd_task` 分派）
- Test: `skills/shared/scripts/tests/test_donegate.py`、`test_tasks.py`、`test_schema.py`

**Interfaces:**
- Produces:
  - 任务字段 `test_exempt_reason: str | None`，≤200 字，`task set <id> --test-exempt-reason "<原因>"`。
  - `schema.PENDING_REASONS == ("deferred-fast", "deferred-guarded", "deferred-audit")`。
  - `tasks.add(project, title, source, derived_from=None, profile=None, depends=None, milestone=None, layer=None, batch=None) -> str`；`batch` 为 `None` 时写入新分配的编号。CLI：`task add … [--batch <组>]`。
  - `tasks.group_diff(project: Project, batch: str) -> str`：组内各卡（按编号排序）登记的非 integration 提交，按 (仓目录, 完整 sha) 去重，每个提交输出一行 `### <repo>@<sha> <任务编号>` 后接 `git show --no-ext-diff --no-textconv <sha>` 全文。组内无卡 → `KeelError("审查组 <batch> 没有任务", 1)`；有卡但无提交 → `KeelError("审查组 <batch> 没有登记提交", 1)`。CLI：`task diff <组>` 打印到标准输出，调用方重定向到文件。
  - donegate 新拒绝（写入 `已完成` / `review_pending` 时）：
    - 无 `kind=test` 提交、`test_exempt_reason` 为空、`review_profile != "move"`、`exploration_mode` 为假 → 报错含「没有登记测试提交」与「--test-exempt-reason」。
    - 有 `kind=test` 但没有非 test、非 integration 的提交 → 报错含「没有代码提交」。
- Consumes: `donegate._repo_dir(project, repo, sha, decl)`、`donegate.declaration(project)`（解析仓目录，`group_diff` 复用，不另写解析）。

- [ ] **Step 0: 协调检查**。跑 Global Constraints 里的 `git diff main...feat/parallel-dev --stat` 命令；有输出 → 停下报告协调会话，等回复再继续。

- [ ] **Step 1: 改写与新增完成门测试**（`test_donegate.py`）

  - 删 `test_gate_skipped_without_test_commits_or_move`，改为 `test_behavior_card_without_test_rejected`：`add()`、`reg("abcdef1")`，`assert_rejected(("--status", "已完成"), "--test-exempt-reason")`。
  - `test_exempt_reason_allows_code_only`：同上登记后 `task set T-1 --test-exempt-reason "纯配置" --status 已完成` 返回 0。
  - `test_exploration_mode_allows_code_only`：`--exploration-mode true --status 已完成` 返回 0。
  - `test_no_commits_rejected`：不登记任何提交，`assert_rejected(("--status", "已完成"), "没有登记测试提交")`。
  - `test_test_commit_without_code_rejected`：只 `make_commit({"tests/test_a.py": "x"})` 并 `reg(sha, test=True)`、`record()`，`assert_rejected(("--status", "已完成"), "没有代码提交")`。
  - 其余已有用例（顺序、冻结、move、合入）照旧须过；`PENDING` 常量不变。

- [ ] **Step 2: 新增 schema 测试**（`test_schema.py`）

  - `test_pending_reason_deferred_audit`：`errs(status="review_pending", batch="F-001", due="2026-12-01", pending_reason="deferred-audit") == []`。
  - `test_test_exempt_reason_cap`：`errs(test_exempt_reason="x" * 201)` 非空；`"x" * 200` 为空。

- [ ] **Step 3: 新增台账测试**（`test_tasks.py`）

  - `test_add_batch_defaults_to_new_id`：`task add` 不带 `--batch`，`task get T-1` 输出含 `"batch": "T-1"`。
  - `test_add_batch_explicit`：`--batch F-001` → 含 `"batch": "F-001"`。
  - `test_diff_group_excludes_other_group_and_integration`：建 T-1（`--batch F-001`）、T-2（`--batch F-002`）、T-3（`--batch F-001`），在同一仓依次做提交 a（T-1 测试）、b（T-2 代码）、c（T-1 代码）、d（T-3 代码），另给 T-1 登记一个 `--kind integration --branch main` 指向 d；`task diff F-001` 输出含 a、c、d 的 `### ` 头行各一次，不含 b；d 只出现一次（去重）。
  - `test_diff_group_unknown`：`task diff F-999` 退出码 1，报错含「没有任务」。
  - 改 `test_set_multiple_fields_atomic`（:44）：它在无提交的卡上设 `review_pending`，新门会拒；补 `--test-exempt-reason "夹具"`，断言意图不变。

- [ ] **Step 4: 跑测试确认失败**

  Run: `python3 skills/shared/scripts/keel.py --self-test`
  Expected: 上述新用例失败（`--batch`、`--test-exempt-reason`、`diff` 未知参数，或断言不符），已有用例除被改写的外仍过。

- [ ] **Step 5: 实现**

  - schema：`PENDING_REASONS` 加 `"deferred-audit"`；`TEXT_CAPS["test_exempt_reason"] = 200`；`_TASK_DEFAULTS` 加 `"test_exempt_reason": None`；文本字段循环加该字段；字段说明加「test_exempt_reason：可空，≤200 字，无可测行为的卡登记免测理由」，`batch` 说明改为「审查组：有 F 为 F 编号，无 F 为本卡编号；task add 缺省为本卡编号；status=review_pending 时必填」。
  - tasks：`SET_FIELDS` 末尾加 `"test_exempt_reason"`；`add` 加 `batch` 参数写进 `extra`；新增 `group_diff`。
  - donegate：在 `check` 的「老任务不碰 git」早返回之前加两条判定（Interfaces 所列），报错文字写明出路：先补 Commit T 并 `task commit … --kind test` 登记，无可测行为时 `task set <id> --test-exempt-reason "<原因>"`；只登记了测试时登记 Commit 1。早返回条件保持原样（豁免卡仍不碰 git）。
  - keel.py：`task add` 加 `p.add_argument("--batch")` 并传给 `tasks.add`；`tp.add_parser("diff").add_argument("batch")`；`cmd_task` 加 `elif k == "diff": print(tasks.group_diff(project, a.batch), end="")`。

- [ ] **Step 6: 跑全套检查**

  Run: `bash scripts/check-python.sh`
  Expected: 末行 `check-python OK`。

- [ ] **Step 7: 提交**

```bash
git add skills/shared/scripts
git commit -m "feat(keel): 完成门要求行为卡有测试提交，新增审查组缺省值与 task diff"
```

### Task 2: 共享层 constraints.md

**Files:**
- Modify: `skills/shared/constraints.md`（frontmatter `spec_version` 与 notes；review_profile 四档表；质量地板第 2 条；完成门节 :589-600；review_pending 节 :605-612；台账字段表 :617、:640）

**Interfaces:**
- Consumes: Task 1 的字段名与命令。
- Produces: 锚点不变（dev-workflow、verify 照旧链接 `#完成门工具检查`、review_pending 节）。spec_version 升为 `shared-constraints.v22`。

- [ ] **Step 1: 改 review_profile 表**为设计稿 §4.4：档只决定组审查深度（fast 组只 verify；含 guarded/audit 加异种模型外审；move 不进组审查）。删掉「何时审、逐卡审」相关文字。
- [ ] **Step 2: 质量地板第 2 条**改为「Commit T 之后测试冻结」；其余条不动。
- [ ] **Step 3: 完成门节**：触发条件改为「写入 `已完成` / `review_pending` 时都查」；表格加一行「行为卡有测试提交｜无 `kind=test` 时｜须登记 `test_exempt_reason`，或为 `move` 档 / 探索模式；有测试提交时须有代码提交」。
- [ ] **Step 4: review_pending 节**：audit 也进入；`batch` = 审查组（§4.0 一句话定义 + 链 dev-workflow §审查组）；`pending_reason` 取值加 `deferred-audit`。
- [ ] **Step 5: 删 INT**：删 `int_review_state` 行（:617）及 :609 一带 INT 相关文字；`rg -n 'INT_|int_review_state' skills/shared` 无命中。
- [ ] **Step 6: spec_version** 升 v22，notes 加一行「v22：档位改为组审查深度；完成门要求行为卡测试提交；删 INT 自审」。
- [ ] **Step 7: 检查并提交**

  Run: `git diff --check && rg -n 'spec_version: shared-constraints' skills/shared/constraints.md`
  Expected: 无空白错误；显示 v22。（成稿时其他 skill 不引用该版本号，无需同步。）

```bash
git add skills/shared/constraints.md
git commit -m "refactor(shared): 档位改为组审查深度，完成门覆盖行为卡测试提交，删 INT 自审"
```

### Task 3: dev-workflow SKILL.md 重写，删 execution-flow.md

**Files:**
- Modify: `skills/dev-workflow/SKILL.md`
- Delete: `skills/dev-workflow/references/execution-flow.md`
- Modify: `skills/refactor/references/rewrite-flow.md:61`（表征测试链接改指 `../../dev-workflow/SKILL.md#做一张卡`）

**Interfaces:**
- Produces（其他任务与 skill 链接这些锚点，标题须逐字使用）：`## 审查组`、`## 做一张卡`、`## 一次调用`、`## 组审查`、`## 停点与问用户`、`## 摘要`。保留已被外部引用的锚点：施工前 `rg -n 'dev-workflow/SKILL.md#' skills docs README.md` 列出全部，删掉的锚点改链到新标题。
- Consumes: Task 1 命令、Task 2 锚点。

- [ ] **Step 1: 列外部引用**。跑上面的 `rg`，把结果记进提交说明草稿，Step 4 逐条改链。
- [ ] **Step 2: 按设计稿 §4.8 重写正文**，章节顺序：触发与入口 → 失效门 → 审查组（§4.0）→ 做一张卡（§4.1，含表征测试先绿、inline 简短契约、登记命令块、断点续做三分支、子代理只用于三种情况）→ 一次调用（§4.2）→ 组审查（§4.3 一段 + 链 verification-flow）→ 停点与问用户 → 摘要。
  - 摘要字段含：每卡 Commit T / Commit 1 sha、测试结果与退出码、注错记录、各审查组状态（「组 X 已审 / 还差 N 张未提交」）。
  - 外审只写「按 adversarial-review 选异种模型」并链接。
  - 提交格式只留「提交信息不写 keel 编号」一句 + 链 commit-convention。
  - 删除项按设计稿 §4.8 第一条与 §6 清单；删除依据写进提交说明。
- [ ] **Step 3: 删 execution-flow.md** 并处理引用：`git rm skills/dev-workflow/references/execution-flow.md`；`rg -n 'execution-flow' skills docs README.md` 每处改链或删除，直到只剩 `docs/superpowers/**` 历史文档。
- [ ] **Step 4: 改外部链接**（Step 1 清单 + rewrite-flow.md:61）。
- [ ] **Step 5: 检查**

  Run: `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills 2>&1 | rg 'dev-workflow|refactor'; wc -c skills/dev-workflow/SKILL.md`
  Expected: dev-workflow 的 `skill/size-cap` 消失；字节数 ≤ 20480（超出但 ≤ 24000 时在提交说明写明原因）。死链类告警只允许出现在 Task 4 将改的 references 文件上。

- [ ] **Step 6: 提交**

```bash
git add -A skills/dev-workflow skills/refactor
git commit -m "refactor(dev-workflow): 一卡一上下文，删 Test/Impl 双子代理与逐卡审查，正文压到 24KB 内"
```

### Task 4: dev-workflow references 对齐

**Files:**
- Modify: `skills/dev-workflow/references/task-orchestration.md`、`verification-flow.md`、`auto-mode.md`、`inline-entry.md`、`skeleton-examples.md`、`ui-quality-checklist.md`
- Modify: `skills/dev-workflow/CLAUDE.md`

**Interfaces:**
- Consumes: Task 3 的 SKILL.md 标题锚点。
- Produces: `verification-flow.md` 保留 `### 集中清审` 锚点（verify/SKILL.md:28 引用），新增 `## 组审查` 为正文主节。

- [ ] **Step 1: task-orchestration.md**：留指定符解析、拓扑排序、里程碑分段与段末停点、检查点、批量报告；批初基线一次；删 Test/Impl 协议（:532-649）、续做状态机与信号表、传播闸（:124-131）、Step 1.5、每卡基线（:578-585）。:133 的误报一并消失或改链。
- [ ] **Step 2: verification-flow.md** 改写为组审查：触发（组内无 `待开发`/`进行中`，`task list --fields id,status,batch`）、材料（`.keel/bin/keel task diff <组> > audit/<组>/review.diff`）、对照依据、谁审（verify 一次含 UI 对齐；按 §4.4 决定是否外审）、收敛（范围外 `backlog park`；Blocker 开修复卡同组；第二轮仍有 Blocker 停下问用户）、结果状态、move 判定、post-commit 恢复。删 Phase 1~3、INT、示范报告、AC 类型×证据矩阵、修复安全网、EXT 真值表与 L2 细节。`### 集中清审` 下写「用户经 verify（清审）发起时走本节同一套」。
- [ ] **Step 3: auto-mode.md**：架构一句引用 SKILL.md `#一次调用`；决策表只列各确认点在 headless 下的处理；删与 SKILL.md 重复的安全不变量与重试伪代码。
- [ ] **Step 4: inline-entry.md**：物化 stub 时写 `batch`（无 F 用本卡编号，即 `task add` 缺省）；保留简短契约作测试依据。
- [ ] **Step 5: skeleton-examples.md、ui-quality-checklist.md**：删 `test.skip` 微步骤与 Test Agent / Impl Agent 分工表述；UI 卡测试先行。
- [ ] **Step 6: CLAUDE.md** 重写为新结构下的维护说明（文件职责一行一个，不复述流程）。
- [ ] **Step 7: 检查**

  Run: `rg -n -w 'Test Agent|Impl Agent|INT_REVIEWED|INT_UNRESOLVED|int_review_state|Sprint Contract' skills/dev-workflow`
  Expected: 只剩 inline-entry.md 中「简短契约」若用到的说法；其余零命中。`health-lint` 对 dev-workflow 零告警。

- [ ] **Step 8: 提交**

```bash
git add skills/dev-workflow
git commit -m "refactor(dev-workflow): references 改为组审查，删逐卡自审、双代理协议与续做状态机"
```

### Task 5: executor-mode.md（需协调）

**Files:**
- Modify: `skills/dev-workflow/references/executor-mode.md`

**Interfaces:**
- Consumes: SKILL.md `#做一张卡`。
- Produces: 交卡字段：Commit T sha、Commit 1 sha、测试结果与退出码、注错记录（位置 + 变红测试名）。

- [ ] **Step 1: 协调检查**（同 Task 1 Step 0，只看本文件）。
- [ ] **Step 2: 改写**：步骤改为一句「按 SKILL.md 做一张卡」；只留执行者差异：判定、不写台账与 `audit/`、交卡字段（上列）；删 Sprint Contract 与逐卡审查结论字段。
- [ ] **Step 3: 检查并提交**

  Run: `git diff --check && rg -n 'Sprint Contract|审查结论' skills/dev-workflow/references/executor-mode.md`
  Expected: 无输出。

```bash
git add skills/dev-workflow/references/executor-mode.md
git commit -m "refactor(dev-workflow): 执行者模式引用做卡流程，交卡字段去掉契约与逐卡审查"
```

### Task 6: verify 对齐

**Files:**
- Modify: `skills/verify/SKILL.md`（清审段 :28 一带）
- Modify: `skills/verify/references/run-and-accept.md`（验实现可一次含 UI 对齐）
- Modify: `skills/verify/references/realign.md`（:67 措辞；新增迁移条目）

- [ ] **Step 1: 清审**改为「按 dev-workflow 组审查执行（链 `verification-flow.md#集中清审`）」，删 verify 侧逐卡清审细则；同一组已外审过不重复外审。
- [ ] **Step 2: run-and-accept.md**：UI 卡有设计稿时，验实现与 UI 对齐在同一次调用里做（删「禁止合并」类表述）。
- [ ] **Step 3: realign.md** 加迁移条目（设计稿 §7 四条）：未收尾旧卡按 04「关联需求」第一个 F 补 `batch`，无 F 用本卡编号；旧 review_pending 卡的批次号（含 `migrated-v3`）一并改写；已有代码提交的旧卡一次性 `--test-exempt-reason "升级前旧卡，无 Commit T"`；关联多个 F 的旧卡逐张问用户拆卡或只归第一个 F，未决前不进新流程。:67「Test Agent」改为「写测试的执行者」。
- [ ] **Step 4: 检查并提交**

  Run: `git diff --check && python3 skills/pipeline/scripts/health-lint.py --skills-dir skills 2>&1 | rg verify`
  Expected: 无新增告警。

```bash
git add skills/verify
git commit -m "refactor(verify): 清审走 dev-workflow 组审查，realign 加审查组迁移"
```

### Task 7: adversarial-review 外审选异种模型

**Files:**
- Modify: `skills/adversarial-review/references/external-reviewer-integration.md`（:36、:502 一带）
- Modify: `skills/adversarial-review/SKILL.md`（:379）
- Modify: `skills/adversarial-review/references/cross-validation.md`（如有「只用 codex」复述）

- [ ] **Step 1: 收真源**：`rg -n '只用 codex|不调 agy|embedded-headless' skills/adversarial-review` 列全部复述。
- [ ] **Step 2: 写规则一处**（external-reviewer-integration.md）：外审方实际模型族须与宿主不同（沿用 :502 的模型族判定）；可用性按现有冒烟检测；审查材料以文件交给外审方，agy 用 `--add-dir` 读；都不可用 → `EXT_BLOCKED` 并停下问用户，⛔ 不退回同模型。
- [ ] **Step 3: 删复述**：:36 与 SKILL.md:379 改为链到 Step 2；Step 1 其余命中同样处理。
- [ ] **Step 4: 检查并提交**

  Run: `rg -n '只用 codex|不调 agy' skills; wc -c skills/adversarial-review/SKILL.md`
  Expected: 零命中；SKILL.md 正文仍 ≤ 24000 字节（health-lint 无 size-cap）。

```bash
git add skills/adversarial-review
git commit -m "feat(adversarial-review): 外审按模型族选异种模型，去掉只用 codex 的限制"
```

### Task 8: system-design 拆任务规则

**Files:**
- Modify: `skills/system-design/references/task-breakdown.md`（§追溯与设计稿、§粒度与依赖、§写入与增量更新）
- Modify: `skills/system-design/templates/task-template.md:174`

- [ ] **Step 1**：§追溯与设计稿「每卡直接关联 F」→「每卡最多关联一个 F，跨 F 的工作拆卡」。
- [ ] **Step 2**：§粒度与依赖加一条：每个 F 依赖最前的卡打通一条最薄的端到端路径（入口到存储或输出），其余卡在其上加宽；F 无端到端路径（纯库、纯配置）时在卡上注明不适用。
- [ ] **Step 3**：§写入与增量更新：`task add` 示例加 `--batch <F 编号>`，无 F 的卡不传（缺省为本卡编号），链 dev-workflow `#审查组`。
- [ ] **Step 4**：task-template.md:174 UI 卡「先实现再补测试」改为测试先行；无可测行为时登记 `--test-exempt-reason`。
- [ ] **Step 5: 检查并提交**

  Run: `git diff --check && rg -n '先实现再补测试' skills`
  Expected: 零命中。

```bash
git add skills/system-design
git commit -m "feat(system-design): 每卡最多一个 F、F 首卡打通端到端、建卡写审查组"
```

### Task 9: 措辞与文档对齐

**Files:**
- Modify: `skills/system-design/templates/design-template.md:106`、`skills/system-design/references/design-boundary-guide.md:19`（「Test Agent」→「写测试的执行者」）
- Modify: `README.md:139`、`docs/architecture.md`（dev-workflow 描述：一卡一上下文、按 F 集中审查、异种模型外审）

- [ ] **Step 1: 改措辞与描述**；`docs/architecture.md` 若有决策编号表，加一条决策并链设计稿。
- [ ] **Step 2: 检查并提交**

  Run: `rg -n -w 'Test Agent|Impl Agent|INT_REVIEWED|INT_UNRESOLVED|int_review_state' skills README.md docs/architecture.md`
  Expected: 只剩 `skills/dev-flow/**`。

```bash
git add skills/system-design README.md docs/architecture.md
git commit -m "docs: dev-workflow 描述对齐一卡一上下文与按 F 审查"
```

### Task 10: 全量验证与走查

**Files:**
- Create: `docs/superpowers/specs/2026-12-21-dev-workflow-lean-walkthrough.md`（走查记录）

- [ ] **Step 1: 机器检查**

  Run（逐条，记录输出）：
  - `bash scripts/check-python.sh` → `check-python OK`
  - `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills` → dev-workflow 零告警；其余告警与基线（main 299338b 上同命令的输出）相同
  - `bash skills/shared/scripts/checks/test-checks.sh` → 通过
  - `git diff --check main...HEAD` → 无输出
  - `rg -w 'Test Agent|Impl Agent|INT_REVIEWED|INT_UNRESOLVED|int_review_state' skills` → 只剩 dev-flow

- [ ] **Step 2: 工具走查**（临时目录，用 `skills/shared/scripts/tests/helpers.py` 的 `make_project` 或手工 `git init` + `keel init`）：行为卡无测试被拒且报错给出 `--test-exempt-reason`；补 Commit T + Commit 1 + record 后通过；两组交错提交的 `task diff` 只含本组；旧 `review_pending` 卡（`batch=migrated-v3`）按 realign 条目改写后分组正确（Review Focus 4）。
- [ ] **Step 3: 规格走查**（按设计稿 §8 前两条，逐步写出会读的文件与执行的命令）：单卡行为卡（核对 Review Focus 3 的摘要）；3 张卡 2 组、一组首卡 audit 且另一卡依赖它（无互相等待）；宿主 Codex → 选 agy、外审全不可用 → `EXT_BLOCKED` 停下（Review Focus 5）；verify（清审）入口不重复外审。
- [ ] **Step 4: 提交走查记录**

```bash
git add docs/superpowers/specs/2026-12-21-dev-workflow-lean-walkthrough.md
git commit -m "docs(specs): dev-workflow 精简走查记录"
```

- [ ] **Step 5: 交付报告**：改了什么、各提交 hash、验证结果、未验证项（真实项目单卡与批量、agy 实际读材料）、可能冲突的文件（keellib、keel.py、tests、executor-mode.md、constraints.md、verify 文件）。⛔ 不升版本、不 push、不合并。
