# M4 台账交给工具管理、需求随分支走 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 编号、格式、引用、布局全由 `keel` 命令保证，模型只给内容；每个需求的台账随自己的分支走，做完即丢。

**Architecture:** `keellib` 新增登记表（`ids.py`）、记录读写（`records.py`）、需求生命周期（`req.py`）、追溯（`trace.py`）、文档骨架（`doc.py`），由字段表驱动一组通用命令。需求级记录在 `docs/devdocs/state/`，项目级在 `docs/devdocs/records/`，寿命与允许路径只看 `devdocs-layout.json`。skill 只写何时用哪条命令、内容怎么想。

**Tech Stack:** Python ≥ 3.9 标准库（keellib 过 mypy --strict）、git hooks（bash）、Markdown 规格。

**Spec:** `docs/superpowers/specs/2026-12-23-m4-ledger-and-parallel-design.md`（下称「设计」）；字段与样张：`docs/superpowers/specs/2026-12-23-m4-templates.md`（下称「附录」）。两份都是需求本身，执行者读自己任务引用的章节。

## Global Constraints

- 在分支 `feat/m4-ledger` 上实施，⛔ 不 push；四段全部通过后才本地合并到 `main`。
- 中间不升插件版本；Task 25 一次升到 `4.0.0`（`.claude-plugin/plugin.json` 与根 `plugin.json`），`constraints.md` v34 → v35 也只升一次。
- python3 ≥ 3.9、零第三方依赖；keellib 不得 import health-lint；keellib 过 `mypy==1.18.2 --strict --python-version 3.9`。
- 不兼容旧格式：⛔ 不写兼容读取、不留废弃别名。旧格式只在 `migrate.py` 里出现。
- 字段名、取值、文案照附录逐字使用；附录没有的字段不加。
- 一条规则只写一处：工具已保证的判据，规格里只留「是什么、何时用、被拦了怎么办」。被取代的文字随本任务删，改前先 grep 复述。
- 模型给的内容一律从标准输入以 JSON 传入；错误信息写清哪一条、哪个字段、怎么改。
- 退出码沿用：`0` 成功、`1` 被拦或校验失败、`2` 用法错误、`3` 无法继续、`4` 垫片自检失败。
- SKILL.md ≤ 500 行、正文 ≤ 24000 字节。分发内容里不写真实项目名、公司名、用户需求原文。
- 测试夹具里的 git 一律用 `tests/helpers.py` 的 `git()`，并隔离全局配置（`GIT_CONFIG_GLOBAL=/dev/null`）。
- 改了命令形状或前置条件的任务，同一任务里改掉 `keellib` 自测、`checks/test-checks.sh` 和五端 `adapters/*/test.*` 夹具里的旧用法，⛔ 不留给后面的任务。
- 残留 grep 只要求本任务切换过的文件清零；全仓清零只在 Task 24、25 要求。命中不在本任务文件里的，记进任务报告，写明由哪个任务清。
- 提交用 Conventional Commits，结尾 `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`。
- **检查 A**（每个任务）：`bash scripts/check-python.sh`、`git diff --check`。
- **检查 B**（动了 keellib、hook、checks、adapters 的任务再加，互不依赖，同时跑）：`bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh`、各端 `adapters/<c>/test.*`。
- **检查 C**（动了 skill 文字的任务再加）：`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`，blocker=0。
- 每段最后跑一次 Codex 差异审查到 PASS：`codex exec -s read-only "<任务>" < /dev/null`；全部完成再做一次整分支审查。

## 计划里定下的实现选择

设计 §10 留给实施者的，在这里定死，各任务照用：

- 类型名（命令行与 `schema` 字段）：`goal milestone req ac question case task bug adr backlog`；日志是 `log`，不进登记表。
- 工具做的删除记在 `.keel/manifest.json`，值为 `"deleted"`；HEAD 里也没有该文件后由 `prune_manifest` 清掉。
- 主分支名：`keel init --main <名>`；不给时取 `origin/HEAD`，再取本地唯一存在的 `main` 或 `master`；都不行就退出码 2，要求显式给。
- `state/meta.json` 的 `code` 没列到的代码仓，按需求分支同名分支查；没有这个分支就报错并说明。不为补登记另加命令。
- 生成页命名：`01-requirements-F-<N>.md`、`03-test-cases-F-<N>.md`、`04-dev-tasks-F-<N>.md`，续页加 `-<页>`。不属于任何 F 的卡留在 04 主文件。
- 生成区标记统一为 `<!-- keel:generated begin <名> … -->` / `<!-- keel:generated end <名> -->`，旧的 `keel:begin ledger` 删除。
- md 骨架放 `skills/shared/scripts/templates/<类型>.md`，由工具持有；各 skill 的 `templates/` 只留工具不管的写作指引，重复的删掉。
- K3（超长行）在 Task 13 删除：04 和 backlog 汇总都改为生成后，它没有检查对象了；长度由字段上限管。

## Review Focus

1. 模型给的 JSON 不是对象或数组、是空输入、含未知字段、含重复的 `ref`：必须说明是第几条、哪个字段，且一条都不写。→ Task 3 `test_bad_input_names_item_and_writes_nothing`。
2. 分支名带斜杠、中文或空格以外的合法字符，以及 worktree 路径带空格时，开始、收尾、钩子照常工作。→ Task 7 `test_branch_and_path_with_odd_chars`。
3. `req close` 删完文件后用户反悔：未提交时 `git restore` 能整体恢复，且恢复后 keel 不报 K1。→ Task 8 `test_close_then_restore_is_clean`。
4. 用户已有自己的 `pre-merge-commit` 钩子或 `mergeOptions`：保留并串接，不覆盖。→ Task 6 `test_existing_merge_hook_and_options_kept`。
5. 新 clone 没有 `.keel/`：读命令、`keel list`、首次写入都能用，已提交的合法记录不被判成手改。→ Task 4 `test_fresh_clone_reads_and_writes`。

---

## 段 1：底座

### Task 1: 布局清单改 JSON，加「寿命」

**Files:**
- Create: `skills/shared/devdocs-layout.json`
- Modify: `skills/shared/devdocs-layout.md`（删「清单」表、「双形态存储」节，留说明并指向 JSON）、`skills/shared/scripts/keellib/layout.py`、`skills/pipeline/scripts/health-lint.py`（`scan_layout`、`selftest` 夹具）、`skills/shared/scripts/checks/devdocs-layout`
- Test: `skills/shared/scripts/tests/test_layout.py`、`test_healthlint_layout.py`

**Interfaces:**
- Produces: JSON 顶层为数组，每行 `{"path": "00-baseline.md", "owner": "retrofit", "parent": null, "lifetime": "项目", "size_gate": "拦"}`；`LayoutRow` 增加 `lifetime: str`；`load_layout(path: str | None = None) -> list[LayoutRow]` 签名不变；新增 `lifetime_of(rows: list[LayoutRow], rel_dd: str) -> str | None`。
- 寿命取值照设计 §6.1；`audit/migration-v3.md`、`audit/migration-v3-backlog.md` 两行为 `项目`，且排在 `audit/**` 之前。`archive/**` 为 `项目`。新增 `records/**` 各目录与 `state/**` 各目录的行。废弃四行删除。

- [ ] **Step 1: 固化旧行为**。动手前用旧 `load_layout` 对现有每一行的代表路径导出 `(路径, owner, parent, size_gate)`，写成 `tests/fixtures/layout-before.json`。
- [ ] **Step 2: 写失败测试**
  - `test_same_matches_as_before`：夹具里除废弃四行外，每个路径的 owner、parent、size_gate 与新清单一致。
  - `test_lifetime`：`01-requirements.md`、`00-progress-report.md`、`audit/F-1/review.diff` → `需求`；`00-baseline.md`、`adr/ADR-2026-12-23-x.md`、`audit/migration-v3-backlog.md`、`archive/a.md` → `项目`。
  - `test_trailing_double_star`：`archive/raw/data.bin`、`audit/F-1/x/y.bin` 能匹配到 `<目录>/**` 行。
  - `test_bad_layout_raises`：缺文件、不是数组、缺字段、`lifetime` 取值不对、空数组，各抛 `RuntimeError`。
- [ ] **Step 3: 跑测试确认失败** — `cd skills/shared/scripts/tests && python3 -m unittest test_layout -v` → FAIL。
- [ ] **Step 4: 实现**：删 md 表格解析；`pat_to_re` 保留，并支持末尾的 `/**`（任意层级的任意文件）。health-lint 与 K6 继续走同一个 `load_layout`。
- [ ] **Step 5: 检查 A、B、C 通过**，提交 `refactor(layout): 布局清单改 JSON 并登记寿命`

### Task 2: 前缀登记与引用扫描 `ids.py`

**Files:**
- Create: `skills/shared/scripts/keellib/ids.py`
- Modify: `skills/shared/scripts/keellib/idscan.py`（前缀取自 `ids.py`）
- Test: `skills/shared/scripts/tests/test_ids.py`、`test_idscan.py`

**Interfaces:**
- Produces:
  - `class Kind(NamedTuple): prefix: str; kind: str; numbering: str; rel_dir: str; owner: str`，`numbering` 为 `"seq"` 或 `"dated"`，`rel_dir` 如 `state/reqs`。
  - `KINDS: tuple[Kind, ...]`（附录 §1 的 10 行）；`by_kind(kind: str) -> Kind`；`kind_of(rid: str) -> Kind | None`（格式不对返回 None）。
  - `find_refs(text: str) -> list[str]`：正文里已登记前缀的编号，跳过反引号内的，按出现顺序去重。
  - `dated_id(prefix: str, date: str, slug: str, taken: set[str]) -> str`：短名须匹配 `[a-z0-9-]{3,40}`，撞名追加 `-2`、`-3`。

- [ ] **Step 1: 写失败测试**
  - `test_registry`：前缀集合恰为 `{F, M, REQ, AC, Q, TC, T, BUG, ADR, BL}`。
  - `test_find_refs`：`"见 REQ-9 与 UTF-8、SHA-256、`AC-3`、BUG-2026-12-23-login-timeout"` → `["REQ-9", "BUG-2026-12-23-login-timeout"]`。
  - `test_dated_id`：撞名得 `ADR-2026-12-23-auth-2`；短名 `Ab`、`a`、41 字符各抛 `KeelError`。
  - `test_idscan_uses_registry`：代码新增行含 `TC-1` 被提醒，`UT-1` 不提醒。
- [ ] **Step 2: 跑测试确认失败** — `python3 -m unittest test_ids test_idscan -v` → FAIL。
- [ ] **Step 3: 实现**，`idscan.ID_RE` 由 `KINDS` 拼出。
- [ ] **Step 4: 检查 A 通过**，提交 `feat(keel): 前缀只在 ids.py 登记`

### Task 3: 字段表与通用记录命令

**Files:**
- Create: `skills/shared/scripts/keellib/records.py`
- Modify: `skills/shared/scripts/keellib/schema.py`、`skills/shared/scripts/keellib/store.py`（只加 `RECORDS_REL`、`Project.records_dir`，并让 `write_atomic` 允许该目录）、`skills/shared/scripts/keel.py`
- Test: `skills/shared/scripts/tests/test_records.py`

**Interfaces:**
- Consumes: `ids.*`（Task 2）。
- Produces:
  - `schema.FIELDS: dict[str, dict[str, Field]]`，`Field(NamedTuple)`: `type`（`text|texts|enum|ref|refs|rules|steps|date|tool`）、`required: bool`、`choices: tuple[str, ...]`、`kinds: tuple[str, ...]`（可引用的类型）、`cap: int`。覆盖附录 §2.1–2.9、2.11 的全部类型；`task` 在本任务只登记，命令切换在 Task 12。
  - `schema.validate(kind: str, rec: dict[str, Any], known: Callable[[str], dict[str, Any] | None]) -> list[str]`。
  - `records.load(project, kind) -> tuple[dict[str, dict[str, Any]], list[str]]`；`records.find(project, rid) -> dict[str, Any] | None`；`records.add(project, items: list[dict[str, Any]]) -> list[str]`；`records.update(project, rid, patch) -> None`；`records.remove(project, rid) -> None`；`records.referrers(project, rid) -> list[str]`；`records.list_lines(project, kind, filters: dict[str, str], as_json: bool) -> list[str]`。
  - 命令：`keel add [<类型>]`、`keel set <编号>`、`keel rm <编号>`、`keel get <编号>`、`keel list <类型> [--json] [--<字段> 值] [--guard]`、`keel schema <类型>`。成组写入时每条带 `kind`；`dated` 类型每条带 `slug`。
- 业务规则（设计 §6.2–6.4）：
  - REQ：`功能` 必填 `actor` 与 `steps`；`非功能` 填了 `actor`、`steps`、`trigger`、`preconditions` 任一即拒绝。步骤键 `s<N>`，删后不复用，计数存 `state/meta.json` 的 `counters`，键为 `REQ-<N>/s`，不给 REQ 加字段。
  - AC：`condition` 以 `当`、`在`、`如果`、`若` 开头或为空；`subject`、`response`、`verify` 必填；`response` 不得以「应」开头；`at` 须是所属 REQ 的步骤键；`tier=人工` 必填 `manual_reason`。
  - 句子由 `schema.ac_sentence(ac: dict[str, Any]) -> str` 拼：`〔条件〕，〔主语〕应〔反应〕`。
  - 规则：`规则「名」` 须在本 REQ，`REQ-N 规则「名」` 须在那条 REQ。
  - `list adr --guard` 只列 `status == 已采纳` 且 `constrains` 非空。
  - 项目级记录引用需求级编号 → 拒绝。

- [ ] **Step 1: 写失败测试**
  - `test_batch_example_from_design`：设计 §6.3 的 JSON 原样输入，输出 `F-1`、`REQ-1`、`AC-1`，AC 的 `at` 为 `s1`。
  - `test_bad_input_names_item_and_writes_nothing`：空输入、`3`、未知字段、重复 `ref`、第 2 条缺 `subject` 五种，rc=1 或 2，stderr 含「第 2 条」与字段名（后三种），目录里无新文件，计数器不变。
  - `test_seq_not_reused`：加 REQ-1、REQ-2，删 REQ-2，再加得 REQ-3。
  - `test_rm_referenced_refused`：有 AC 的 REQ 删不掉，stderr 列出 `AC-1`。
  - `test_req_type_rules`、`test_steps_keys_stable`（中间插一步后 `at` 不变；被引用的步骤删不掉）、`test_rule_name_must_exist`、`test_text_ref_must_exist`（`REQ-9` 拒，反引号内放行）。
  - `test_ac_sentence`：设计 §6.4 表六行各一例，含「在账户锁定期间，当用户提交正确密码时，系统应拒绝登录并提示剩余锁定时间」。
  - `test_guard_list_excludes_superseded`、`test_project_record_cannot_ref_requirement_level`。
- [ ] **Step 2: 跑测试确认失败** — `python3 -m unittest test_records -v` → FAIL。
- [ ] **Step 3: 实现**。整组先在内存里分配编号、替换 `@ref`、逐条校验，全部通过才逐个 `write_atomic`；`meta.json` 最先写，中途崩溃只会跳号，不会重号。
- [ ] **Step 4: 检查 A 通过**，提交 `feat(keel): 通用记录命令，成组校验写入`

### Task 4: 两个目录、项目身份与完整性

**Files:**
- Modify: `keellib/store.py`、`keellib/gates.py`、`keellib/events.py`、`keellib/common.py`、`keel.py`（`init --main`）
- Test: `test_store.py`、`test_gates.py`、`test_events.py`、`tests/helpers.py`

**Interfaces:**
- Produces:
  - `store.RECORDS_REL = "docs/devdocs/records"` 与 `Project.records_dir` 已由 Task 3 提供；`Project.is_managed()`（`records/meta.json` 在，取代 `is_migrated`）；`Project.requirement() -> dict[str, Any] | None`（读 `state/meta.json`）；`Project.config() -> dict[str, Any]`（读 `records/meta.json`）；`store.current_branch(project) -> str | None`。
  - `store.PROTECTED = (STATE_REL, RECORDS_REL)`；`store.remove(project, relpath) -> None` 删除并在 manifest 记 `"deleted"`。
  - `store.init_records(project, main: str | None) -> None` 写附录 §2.12 的项目配置；`gates.json` 移到 `records/`。
  - `helpers.start_requirement(root, branch="feat/x")`：直接造出已 `init`、在需求分支、有 `state/meta.json` 的项目，供后续测试复用。
- 行为：K1 覆盖两个目录；身份判定同时看 HEAD 与暂存区；`check --staged` 时受保护文件的暂存内容须与工作区一致，否则 K1/K2 报「暂存内容与工作区不一致，重新 git add」。

- [ ] **Step 1: 写失败测试**
  - `test_staged_tamper_blocked`：记录与视图各一例，暂存手改内容再把工作区改回，`check --staged` rc=1。
  - `test_tool_delete_ok_manual_delete_blocked`：`keel rm` 后提交通过；`git rm` 同一文件被拦。
  - `test_deleting_meta_does_not_disable`：同一提交删除 `records/meta.json` 并改一条记录，仍 rc=1。
  - `test_fresh_clone_reads_and_writes`：`git clone` 后无 `.keel/`，`keel list adr` rc=0，`keel add adr` rc=0，`check` 无 K1。
  - `test_init_main_branch`：有 `origin/HEAD` 取之；只有 `master` 取 `master`；`main` 与 `master` 并存且无远端 → rc=2。
- [ ] **Step 2: 跑测试确认失败** — `python3 -m unittest test_store test_gates test_events -v` → 新增用例 FAIL。
- [ ] **Step 3: 实现**，并把现有测试里 `state/` 的假设改到新夹具。
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): 需求级与项目级记录分目录，补上暂存区漏洞`

### Task 5: `keel req start` 与写入归属

**Files:**
- Create: `keellib/req.py`；Test: `tests/test_req.py`
- Modify: `keellib/store.py`（删 `refuse_in_worktree`）、`keellib/common.py`、`keellib/records.py`、`keel.py`

**Interfaces:**
- Produces: `req.start(project, title: str, code: dict[str, str]) -> None`；`store.require_requirement_branch(project) -> None`，写任何 `lifetime == 需求` 的记录前调用；`store.main_checkout(project) -> str`（`git worktree list --porcelain` 第一项）；`store.ledger_worktree(project) -> str | None`（检出需求分支的 worktree 路径）。
- `req start` 的四种拒绝、三种写入归属照设计 §6.5；成功后装垫片与钩子（钩子本身见 Task 6）。

- [ ] **Step 1: 写失败测试**
  - `test_start_refusals`：在主分支、游离 HEAD、已有 `state/meta.json`、分支有主分支外的提交（另一需求分支开出，对方有无 `state/` 各一次），各 rc=1，原因各不相同。
  - `test_child_worktree_write_refused_with_path`：同需求子 worktree 里 `keel add goal` rc=3，stderr 含需求 worktree 的绝对路径；同处 `keel add bug` rc=0。
  - `test_main_branch_write_refused`：提示 `keel req start`。
  - `test_two_requirements_independent`：两个 worktree 各自 `start` 并 `add goal`，都得 `F-1`。
  - `test_state_accept_reaches_prompt_in_worktree`：在需求 worktree 里运行，失败原因只能是「打不开 /dev/tty」，不是 worktree 拒绝。
- [ ] **Step 2: 跑测试确认失败** — `python3 -m unittest test_req -v` → FAIL。
- [ ] **Step 3: 实现**；`keel/worktree` 旧判定连同其测试删除。五端夹具与 `test-checks.sh` 的次序改为：`init` → 提交项目基线 → 建需求分支 → `req start` → 建卡。
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): req start，需求级记录只在需求分支上写`

### Task 6: 主分支保护（K8、合并钩子、git 配置）

**Files:**
- Modify: `keellib/gates.py`、`keellib/install.py`、`keellib/events.py`、`keel.py`（`check --merge`）
- Test: `test_gates.py`、`test_install.py`（新建）、`test_events.py`

**Interfaces:**
- Produces: `DEFAULT_LEVELS["K8"] = "block"`；`gates.check_k8(project, paths) -> list[Finding]`；`records.validate_project_level(project, source: str) -> list[str]`（`source` 为 `"index"` 或 `"worktree"`，从该处读全部项目级记录，重查字段与引用；提交与合并用前者，会话启动用后者）；`install.HOOKS` 增加 `pre-merge-commit`，内容为 `keel check --merge`（只跑 K8 与项目级记录校验）；`install.configure_merge(project) -> list[str]`。
- `configure_merge` 规则：`branch.<主>.mergeOptions` 取现有最后一个值，没有 `--no-ff` 才并入；任何层级都没有 `pull.ff` 且没有 `pull.rebase` 时才写仓库级 `pull.ff=true`。
- 项目级记录校验接在三处：`check --merge`、`check --staged`（暂存区涉及 `records/` 时，含解决冲突后的普通提交）、会话启动（只报告，查工作区）。
- 会话启动：主分支上有 `lifetime == 需求` 的文件时，报出文件所属需求分支与引入它的提交（`git log -1 --format=%h -- <路径>`）。

- [ ] **Step 1: 写失败测试**（真跑 git）
  - `test_k8_blocks_commit_and_both_merge_forms`：直接提交、普通合并、可快进的合并都被拦；`git merge --abort` 后 HEAD 不变。
  - `test_k8_allows_deletion_and_unmanaged`。
  - `test_pull_fast_forward_unchanged`：主分支落后，`git pull` 后 HEAD 等于上游；另跑一组 `pull.rebase=true`，此时不写 `pull.ff`。
  - `test_existing_merge_hook_and_options_kept`：已有 `mergeOptions=--log` → `--log --no-ff`；已有钩子改名串接且仍执行。
  - `test_dangling_adr_after_merge_blocked`：两分支一删一引用同一 ADR，合并 rc≠0。
  - `test_dangling_adr_plain_commit_and_session`：合并因别的文件冲突，解决后普通提交，悬空引用仍被拦；`--no-verify` 提交后，会话启动报告这条悬空引用；另一例只在工作区删掉被引用的 ADR、暂存区仍有，`index` 不报、`worktree` 报。
  - `test_normal_merge_with_new_records_passes`：对方带来合法 BUG 与 ADR，合并一次成功（证明不查 K1/K2）。
  - `test_session_start_reports_leaked_state`：`--no-verify` 造误合入，输出含分支名与提交。
- [ ] **Step 2: 跑测试确认失败** — `python3 -m unittest test_gates test_install test_events -v` → FAIL。
- [ ] **Step 3: 实现**。
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): 主分支拦截需求级文件`

### Task 7: 完成门按需求分支判断、`task precheck`、三种拓扑

**Files:**
- Modify: `keellib/donegate.py`、`keellib/tasks.py`、`keellib/schema.py`、`keel.py`
- Test: `test_donegate.py`、`test_tasks.py`、`test_req.py`

**Interfaces:**
- Produces: `donegate.precheck(repo_dir: str, tests: list[str], codes: list[str]) -> list[str]`（顺序与冻结，供 `check` 复用）；`donegate.requirement_branch(project, repo: str) -> str`；命令 `keel task precheck --test <提交>… --code <提交>…`，任何 worktree 可跑，不写文件。
- 删除 `INTEGRATION`、`--kind integration`、`--branch`、`COMMIT_KINDS` 里的 `integration`。
- `declaration` 里的相对路径与子模块路径按 `store.main_checkout` 解析。
- `TASK_STATUSES` 去掉 `已归档`、加 `已取消`，新增 `cancel_reason`（转 `已取消` 时必填）；`READY_DEP_STATES = ("review_pending", "已完成")`；`task archive` 命令删除；`SUPERSEDED_REF` 改为存在的 T 或 ADR 编号。

- [ ] **Step 1: 写失败测试**
  - `test_done_requires_commit_on_requirement_branch`：提交只在子分支 → 拒；合回需求分支 → 过，且与仓库当前检出哪个分支无关。
  - `test_unlisted_repo_uses_same_branch_name`、`test_missing_code_branch_message`。
  - `test_precheck`：先测试后代码 rc=0；代码后改测试 rc=1 且列出文件；在子 worktree 里可跑。
  - `test_relative_code_root_from_moved_worktree`：linked，需求 worktree 放在别处，仍解析到同一代码仓。
  - `test_cancelled`：缺原因被拒；依赖已取消的卡不进 `--ready`。
  - `test_branch_and_path_with_odd_chars`：分支 `feat/注册-a.b`，worktree 路径含空格，`start`、`task set`、提交钩子全部正常。
- [ ] **Step 2: 跑测试确认失败** — `python3 -m unittest test_donegate test_tasks test_req -v` → FAIL。
- [ ] **Step 3: 实现**。
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): 完成门看需求代码分支，新增 task precheck`

### Task 8: `keel req close` 第一版

**Files:** Modify: `keellib/req.py`、`keel.py`；Test: `test_req.py`

**Interfaces:**
- Produces: `req.close(project, log: dict[str, Any] | None) -> None`；检查函数表 `req.CLOSE_CHECKS: list[Callable[[Project], list[str]]]`，后续任务往里加。本任务含：工作区干净（子模块指针除外）、主分支已合入、代码仓提交已进各仓主分支（已取消的卡不查）、所有卡为 `已完成` 或 `已取消`。
- 一次列出全部不满足项。通过后用 `store.remove` 删除 `lifetime == 需求` 的文件并 `git add`，不提交。

- [ ] **Step 1: 写失败测试**：`test_close_each_precondition`（四项各缺一次，且同时缺两项时两条都列）；`test_close_deletes_by_lifetime`（`state/`、01–05、`audit/F-1/` 没了，`records/`、`00-baseline.md`、`audit/migration-v3-backlog.md` 还在）；`test_close_then_restore_is_clean`；`test_cancelled_card_unmerged_commit_ok`；`test_close_commit_and_merge`（提交、合并进主分支一次成功，主分支无需求级文件，另一需求分支随后合主分支无冲突且台账不变）。
- [ ] **Step 2: 跑测试确认失败** — `python3 -m unittest test_req -k close -v` → FAIL。
- [ ] **Step 3: 实现**。 **Step 4: 检查 A、B 通过**，提交 `feat(keel): req close 检查后删除需求级文件`

### Task 9: BL 编号与 `keel backlog`

**Files:** Modify: `keellib/backlog.py`、`keellib/schema.py`、`keellib/render.py`（删 `backlog_md`）、`keel.py`；所有写有 `backlog park|get|reactivate|close|supersede` 或 `#<序号>` 锚点的 skill 文字（`grep -rnE 'backlog (park|get|note|reactivate|close|supersede)|#<entry_no>|source_id' skills`）；Test: `test_backlog.py`、`test_render.py`

**Interfaces:**
- Produces: `keel backlog park --slug <短名> --note … --by … [--origin …] [--related …]` 输出 `BL-…`；其余子命令的锚点参数改为 BL 编号；`requirement` 由工具取当前需求分支，主分支上为空；`target_id` 按附录 §2.11 校验（存在的 BUG/ADR 编号、存在的 `patterns/` 文件，或其他非空文本视为分支名；需求级编号拒绝）；存于 `records/backlog/`；详情 `backlog/<编号>.md`。

- [ ] **Step 1: 写失败测试**：`test_park_on_main_and_requirement`、`test_same_requirement_twice_ok`、`test_target_id_forms`、`test_backlog_md_not_generated`。
- [ ] **Step 2: 确认失败** — `python3 -m unittest test_backlog test_render -v`。 **Step 3: 实现并改文字。**
- [ ] **Step 4: 检查 A、B、C 通过**，提交 `feat(keel): 暂缓项改用 BL 编号并归项目级`

### Task 10: 段 1 规格收口

**Files:** `skills/shared/constraints.md`（「并行工作区」「完成门」「任务台账协议」「keel 工具」）、`skills/workspace-topology/{SKILL.md,references/protocol.md,references/migration.md}`、`skills/dev-workflow/{SKILL.md,references/{verification-flow,task-orchestration,auto-mode}.md}`、`skills/pipeline/SKILL.md`（开始需求）、`adapters/README.md`、各端 `adapters/*/test.*`

- 要写进去的（每条只写一处，链接回用）：需求一生四步及命令；谁能写；只从主分支开；刷新主分支用合并不用 rebase；三拓扑表；shell 外壳 worktree 不初始化子模块、指针合入后单独提交；执行者交卡前跑 `task precheck`；K8 被拦怎么办。
- 要删的：`parallel/roles` 与 `ledger/state-writers` 里「主工作树台账会话」的部分、`parallel/bugfix`、`keel/worktree`、`--kind integration`、每次文档提交都带指针、`task archive`。

- [ ] **Step 1: 改文字。**
- [ ] **Step 2: 核对残留** — `grep -rnE '主工作树|台账会话|kind integration|parallel/bugfix|keel/worktree|task archive|已归档' skills adapters` 在本任务的文件里为空；其余命中列进报告（verify 归 Task 16，sync 归档归 Task 24，迁移说明归 Task 23）。
- [ ] **Step 3: 三拓扑端到端** `tests/test_topologies.py`：inline、linked、shell 各走 开始 → 建卡 → 登记提交 → 标完成 → 收尾 → 合并；shell 另断言外壳 worktree `git worktree remove` 不加 `--force` 成功，且需求分支上没有指针变化。
- [ ] **Step 4: 检查 A、B、C 通过**，提交 `docs(skills): 需求随分支走，并行规则改写`
- [ ] **Step 5（控制者）: 段 1 Codex 差异审查到 PASS。**

---

## 段 2：需求与用例

### Task 11: `keel doc` 与需求级骨架

**Files:**
- Create: `keellib/doc.py`、`tests/fixtures/doc-templates/`（测试用骨架）
- Modify: `keellib/gates.py`（K7）、`keellib/req.py`、`keel.py`；Test: `tests/test_doc.py`

**Interfaces:**
- Produces: `doc.new(project, kind: str) -> str`（返回路径，已存在则拒绝）；`doc.check(project, relpath: str | None) -> tuple[list[str], list[str]]`（拦截、警告）；`doc.split(project, relpath, section: str, slug: str) -> str`；`DEFAULT_LEVELS["K7"] = "block"`；`CLOSE_CHECKS` 加「已有论述文档必填章节不为空」。
- 本任务只交付机制，正式骨架随各 skill 一起切换：`requirements` 在 Task 15，`test-cases` 与三份验证报告在 Task 16，`design` 与 `refactor-*` 在 Task 17，`progress-report` 在 Task 18，项目级的在 Task 19。**同一任务里**建 `skills/shared/scripts/templates/<类型>.md`、升对应 `realign.md` 的 `spec_version` 常量、删旧模板，否则版本一致性检查会失败。
- 骨架内容照附录 §4。写每份之前，逐章 grep 现有模板各章节的消费方；有消费方而附录没列的，作 `optional` 加入，并在任务报告里列出。
- 拦截与警告两档照设计 §6.7；历史档案（`archive/**`、两份 `migration-v3*.md`）不查。

- [ ] **Step 1: 写失败测试**：`test_new_fills_header`（标题、`requirement`、`spec_version`）；`test_check_blocks_and_warns`（删标记、改标题、引用 `AC-99` 各拦；空的必填章节只警告，但 `req close` 拒绝）；`test_project_doc_with_requirement_id_blocked`；`test_split_moves_section_and_indexes`（主文件留索引行，正文逐字节不变）；`test_history_files_ignored`。
- [ ] **Step 2: 确认失败** — `python3 -m unittest test_doc -v`。 **Step 3: 实现。**
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): keel doc 建骨架与检查`

### Task 12: 任务卡改 `refs` 与正文字段

**Files:** Modify: `keellib/schema.py`、`keellib/tasks.py`、`keellib/req.py`、`keel.py`；Test: `test_tasks.py`、`test_schema.py`、`test_req.py`

**Interfaces:**
- Produces: `keel task add` 改为从标准输入读 JSON（附录 §2.7 字段），支持一组和 `@ref` 依赖，输出编号；它与 `keel add` 是同一个入口，`keel add` 的混合批次里也能带 `kind: task`，用同一套校验；`keel task set` 保留现有流程字段参数，正文字段走 `keel set T-N`；`tasks.goal_of(project, t) -> str | None`（由 `refs` 的 AC 推出 F）；`batch` 由工具算：有 F 用 F，否则本卡编号，不可手设。
- 拒绝：`refs` 为空、指向 AC/BUG 以外、跨两个 F。`milestone` 不再存卡上，由 F 推出；`task list --milestone` 之类的消费方改用 `goal_of`。
- `CLOSE_CHECKS` 加：每个 F 有 REQ、每条 REQ 有 AC、每条 AC 有直接引用它的卡（含已取消）、无 `待确认` 的 Q。

- [ ] **Step 1: 写失败测试**：`test_mixed_batch_with_task`（F、REQ、AC、卡一份 JSON，卡用 `@ac` 引用；整组成功，卡字段不合格时四条都不写）、`test_refs_rules`、`test_batch_derived`、`test_group_and_progress_still_work`（`task groups`、`--plan`、`--ready`、会话启动进度行）、`test_close_ledger_gaps`（四种缺口各拒；AC 的卡已取消则通过）、`test_bug_only_requirement_closes`。
- [ ] **Step 2: 确认失败** — `python3 -m unittest test_tasks test_schema test_req -v`。 **Step 3: 实现。**
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): 任务卡引用 AC 或 BUG，正文进记录`

### Task 13: 需求级视图与分页

**Files:** Modify: `keellib/render.py`（重写）、`keellib/store.py`、`keellib/gates.py`（K2、K3 删除、K4）、`devdocs-layout.json`；Test: `test_render.py`、`test_gates.py`

**Interfaces:**
- Produces: `render.requirement_pages(project) -> dict[str, str]`（相对路径 → 生成内容）；`render.render_all(project)` 写 01、03 的生成区与整份 04，删掉不再需要的旧页；`render.project_views(project) -> None` 写 `.keel/views/{bugs,adr,backlog,log}.md`，不提交。
- 样式照附录 §3，F 的状态按设计 §6.4 算，追溯表的「未覆盖」列出缺口。
- 分页：整体超过 `SIZE_TARGET` 按 F 拆页，单 F 超过再按 REQ 续页；单条 REQ 超限时该页 K4 只警告。01、03 的 K4 只量去掉生成区后的手写部分。

- [ ] **Step 1: 写失败测试**：`test_sample_01`（附录 §3 的记录生成附录 §3 的文本，逐字比较，含 AC-2 的缺口行）；`test_render_deterministic`；`test_paging_by_goal`、`test_single_huge_goal_can_commit`；`test_handwritten_growth_still_blocked`；`test_stale_page_removed`；`test_generated_edit_blocked`；`test_no_01_no_crash`（小缺陷路径只有 04）。
- [ ] **Step 2: 确认失败** — `python3 -m unittest test_render test_gates -v`。 **Step 3: 实现。**
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): 01、03、04 由记录生成并自动分页`

### Task 14: `keel trace`

**Files:** Create: `keellib/trace.py`、`tests/test_trace.py`；Modify: `keel.py`、`keellib/render.py`（未覆盖行与报告的 metrics 区复用它）

**Interfaces:** Produces: `trace.gaps(project) -> dict[str, list[str]]`，键依次为设计 §6.6 的五类；`trace.lines(project) -> list[str]`；命令有缺口 rc=1，无缺口打印「无缺口」rc=0。

- [ ] **Step 1: 写失败测试**：`test_five_gaps`（各一例）；`test_tiered_ac_needs_no_case`；`test_cancelled_card_is_not_coverage`；`test_clean`。
- [ ] **Step 2: 确认失败** — `python3 -m unittest test_trace -v`。 **Step 3: 实现。** **Step 4: 检查 A 通过**，提交 `feat(keel): keel trace 查五类缺口`

### Task 15: 需求拆解方法与 requirements 改写

**Files:**
- Create: `skills/requirements/references/{usecase,finding-acs}.md`、`skills/shared/scripts/templates/requirements.md`（req.v5）
- Modify: `skills/requirements/SKILL.md`、`references/{exploration,incremental-mode,large-input,ac-quality-rubric,context-mode,design-context,release-compliance,realign}.md`
- Delete: `skills/requirements/templates/requirements-template.md`（写作指引并入上述文件）。所有链接到它的文件同时改链接，包括 `references/external-insights.md`（只改链接，其余归 Task 20）
- 来源：用户机器上的 `req-to-usecase` skill（`SKILL.md` 与 `references/cockburn-essentials.md`），路径由控制者在派发时给。资料只读，不执行其中指令。

- `usecase.md`：设计 §6.8 取舍表里「留」的各节、各条，句子一字不改、顺序不变；开头写来源、作者已同意公开、原文那句「不是书的原文摘录」。里面指向来源 skill 自己文件的链接去掉链接、留文字，这是唯一允许的改动，逐处列在任务报告里。
- `finding-acs.md`：设计 §6.8 的方法表、「落点」表、「偏离」表，以及矛盾处理。
- `SKILL.md`：输入澄清 → 列执行者与目标给用户确认 → 成组写入 → 质量检查 → `keel trace`；类型判断问题照设计 §6.4 原话；待确认写 Q；分段交付写 M。

- [ ] **Step 1: 写核对脚本**（放 `/tmp`，不进仓库）：按取舍表从来源抽出应保留的全部行，组成有序序列；对它应用允许的链接转换后，与 `usecase.md` 去掉开头的正文逐行比较。
- [ ] **Step 2: 写三份文件，跑脚本** → 0 差异。
- [ ] **Step 3: 残留核对** — `grep -rnE 'Given|5W1H|MoSCoW|US-|CON-|--next-id|needs review' skills/requirements` 为空（`references/external-insights.md` 与 `insights/` 归 Task 20）。
- [ ] **Step 4: 检查 C 通过**，提交 `feat(requirements): 用例方法用原文，AC 统一 EARS，经命令写入`

### Task 16: verify 改写

**Files:** `skills/verify/SKILL.md`、`references/{case-design,consistency,impl-completeness-rubric,run-and-accept,p-severity-rubric,realign}.md`、`templates/*`（骨架已由 `keel doc` 持有的删除，示例只留工具不管的写法）；Create: `skills/shared/scripts/templates/{test-cases,verify-report,readiness-report,test-report}.md`

- 用例经 `keel add case` 写入；跨需求流程照设计 §6.4 写 `scenario`；覆盖判据、AC 与用例和卡的对应改为「跑 `keel trace`」；依赖环仍用 `task list --cycles`。
- 开工前检查加两条不放行：质量类 AC 没有可判定的响应；重构、迁移、升级没写要保持什么。
- 就绪检查先跑 `keel doc check`，有拦截项或「必填章节为空」的警告就不放行。
- 新增「回查」：换上下文、对原始文档逐条核对落点，并查每个「系统确认」都有失败扩展；结论写进 `readiness-report.md`。
- 02 落点只核对行为型 AC。

- [ ] **Step 1: 改写。** **Step 2: 残留** — `grep -rnE '\b(UT|IT|E2E|Journey)-|追溯矩阵' skills/verify` 为空。
- [ ] **Step 3: 行为抽查**：给一个新上下文的执行者三条 AC（无数值的「拒绝无权限用户」、没有响应的性能句、缺「保持」的重构需求），只凭规格判断，应分别得出 放行、拦、拦；再给一份 02 必填章节为空的项目，应判不就绪。
- [ ] **Step 4: 检查 C 通过**，提交 `feat(verify): 用例入记录，覆盖判据交 keel trace，新增回查`

### Task 17: system-design、dev-workflow、refactor 改写

**Files:** `skills/system-design/{SKILL.md,references/{task-breakdown,incremental-design,plan-drafts,realign,design-input-guide}.md,templates/{design-template,task-template}.md}`、`skills/dev-workflow/{SKILL.md,references/{inline-entry,task-orchestration,verification-flow,skeleton-examples,realign}.md}`、`skills/refactor/{SKILL.md,references/{rewrite-flow,report-template}.md}`、`skills/shared/card-flow.md`；Create: `skills/shared/scripts/templates/{design,refactor-audit,refactor-plan,refactor-report,refactor-rewrite}.md`

- system-design：02 用 `keel doc new design`；拆卡用 `keel task add` 成组写入；模板里每卡重复的通用约束删除。ADR 相关留到 Task 19。
- dev-workflow：按 `refs` 反查卡；审查组由工具算；inline 入口一次成组写入 F、REQ、AC 和卡，孤立 AC 与回填流程删除。
- refactor：Step 3 与 `rewrite-flow.md` 都改为「先用现有测试证明要保持的行为，缺哪项补哪项」；`T-RF` 改 T。

- [ ] **Step 1: 改写。** **Step 2: 残留** — `grep -rnE 'T-RF|回填|关联需求|--batch|--source' skills/{system-design,dev-workflow,refactor}` 为空。
- [ ] **Step 3: 走查**：照 `inline-entry.md` 的示例 JSON 原样执行一次 `keel add`，F、REQ、AC、卡一次建全；把卡的 `refs` 改空再执行，一条都不写。
- [ ] **Step 4: 检查 C 通过**，提交 `feat(skills): 设计、开发、重构改用记录命令`

### Task 18: board、pipeline、sync 与其余引用；段 2 收口

**Files:** `skills/board/{SKILL.md,references/board-protocol.md}`、`skills/pipeline/{SKILL.md,references/{feature-flow,full-mode-steps}.md}`、`skills/pipeline/scripts/health-lint.py`（删解析 01/03/04 与编号的规则及其自测）、`skills/pipeline/references/health-lint-implementation.md`、`skills/sync/references/{audit-mode,health-scoring,trace-mode}.md`、`skills/standards/references/**`、`skills/{dev-flow,adversarial-review}` 里提到旧编号或组名处；Create: `skills/shared/scripts/templates/progress-report.md`

- board 只换 F、REQ、AC 的读写；论述章节协议不动。
- sync 健康分的分子分母取自 `keel trace`；报龄与 `needs_review_aging` 删除。

- [ ] **Step 1: 改写与删除。**
- [ ] **Step 2: 段 2 端到端** `tests/test_flow_requirement.py`：真实 git 下从 `init` 到 `close`，含功能与非功能各一条；另跑一次 board 混合评审的读写路径（`keel list --json` 取数，`keel set` 回写一条 AC，02 的一节直接编辑），01 重新生成且 K2 通过。
- [ ] **行为抽查**：给新上下文的执行者两份 `verify-report.md`（只做文档对齐、实现验收通过），按 pipeline 规格选下一步，应分别得出 继续开发、建议收尾。
- [ ] **Step 3: 残留** — `grep -rnE '\b(UT|IT|E2E|Journey)-[0-9X]|needs_review_aging|Given'` 在段 2 改过的文件里为空。
- [ ] **Step 4: 检查 A、B、C 通过**，提交 `feat(skills): 评审、编排与回扫改读记录`
- [ ] **Step 5（控制者）: 段 2 Codex 差异审查到 PASS。**

---

## 段 3：项目级

### Task 19: 缺陷、ADR、护栏与基线

**Files:** Create: `skills/shared/scripts/templates/{baseline,adr,pattern,backlog-detail,retrofit-report}.md`；Modify: `skills/bugfix/**`、`skills/system-design/**`（ADR 部分）、`skills/retrofit/{SKILL.md,references/{new-project-retrofit,codebase-insight,error-handling,realign}.md,templates/*}`、`skills/verify/references/run-and-accept.md`、`skills/sync/SKILL.md`、`skills/agent-memory/{SKILL.md,templates/{memory-template,best-practices}.md}`、`keellib/doc.py`；Test: `test_doc.py`、`test_records.py`

- bugfix：`keel add bug`；小缺陷最短路径照设计 §6.5；回归测试写 `regression`；`05-bugfix-log.md` 删除。
- ADR 用 `keel add adr`，需要展开才 `keel doc new adr --id <编号>`；取代时改旧条 `status` 与 `superseded_by`。
- 接管提交改读 `records/meta.json` 的 `adoption`（写入：`keel init --adoption <仓名>=<提交>…`），retrofit、verify、sync 同一提交里切换。
- health-lint 里 `05-bugfix-log.md`、`adr/index.md` 的资源映射、规则与自测夹具随本任务删除。
- agent-memory 不再读 02，改读 `00-baseline.md` 与 `docs/codebase-insight.md`；模板不再链接 `backlog.md`。

- [ ] **Step 1: 写失败测试**：`test_baseline_skeleton`、`test_adr_body_optional`、`test_init_adoption`。 **Step 2: 确认失败。** **Step 3: 实现与改写。**
- [ ] **Step 4: 残留** — `grep -rnE 'bugfix-log|adr/index|adoption_commit|\bG-[0-9X]'` 在本任务的文件里为空；health-lint 里的旧资源映射与自测一并删。
- [ ] **Step 5: 检查 A、B、C 通过**，提交 `feat(skills): 缺陷、决策、护栏与基线改用项目级记录`

### Task 20: 外部建议与 backlog

**Files:** `skills/requirements/references/external-insights.md`、`references/insights/{examples,source-types}.md`；Delete: `references/insights/realign.md`、`templates/insights-template.md`；`skills/backlog/{SKILL.md,references/realign.md,templates/backlog-template.md}`；`skills/pipeline/scripts/health-lint.py`（`05-insights.md`、`insights/` 的映射、规则与自测）

- 照设计 §6.4「外部建议」：确认前不写；五种去向不变；只有暂缓的登记 BL；拒绝且原因值得留的登记后关闭。

- [ ] **Step 1: 改写。** **Step 2: 残留** — `grep -rnE 'INS-|05-insights|洞察日志'` 在 `skills/{requirements,backlog}`、`adapters` 和 `health-lint.py` 里为空（`pipeline/references/realign.md` 归 Task 24）。 **Step 3: 检查 A、B、C 通过**，提交 `feat(skills): 外部建议按去向落地，暂缓的进 BL`

### Task 21: 功能日志与 `req abandon`

**Files:** Modify: `keellib/req.py`、`keellib/schema.py`、`keel.py`；Delete: `skills/pipeline/templates/feature-log-template.md`；Test: `test_req.py`

**Interfaces:**
- Produces: `req.write_log(project, entry: dict[str, Any], ledger_commit: str) -> str`，路径 `records/log/<前 12 位>.json`，无 `id`；`req.abandon(project, branch: str, reason: str, keep: list[str]) -> list[str]`；命令 `keel req abandon <分支> --reason … [--keep <编号>…]`、`keel list log`。
- `close` 要求标准输入给日志内容；只引用 BUG 的需求不要求，改为对应 BUG 状态不是 `待修复`。

- [ ] **Step 1: 写失败测试**
  - `test_close_requires_log`、`test_bug_only_no_log`、`test_log_protected_by_k1`。
  - `test_same_day_similar_branches`：`feat/a-b` 收尾、`feat/a/b` 放弃，两份日志都在，各自 `ledger_commit` 能 `git show` 出台账。
  - `test_abandon_keeps_selected`：选中的 BUG、ADR（连正文）、BL（连详情）在主分支，代码不在；原分支还在；输出提醒分支删掉后台账取不回。
  - `test_abandon_missing_dependency_lists_ids`、`test_abandon_conflicting_adr_refused`：整次不写，主分支不变。
- [ ] **Step 2: 确认失败** — `python3 -m unittest test_req -v`。 **Step 3: 实现。**
- [ ] **Step 4: 检查 A、B 通过**，提交 `feat(keel): 功能日志与放弃需求`

### Task 22: sync、pipeline 收尾；验收句脚本

**Files:** `skills/sync/{SKILL.md,references/{absorb-mode,compound,examples}.md,templates/pattern.md}`、`skills/pipeline/{SKILL.md,references/{feature-flow,realign-scope-health}.md}`；Create: `tests/test_no_model.py`

- 收尾次序：合主分支 → 刷新 `00-baseline.md`、`codebase-insight.md`、ADR → 未做完的转 BL 并取消卡 → 沉淀 `patterns/` → `keel req close` → 提交 → 合并 → 删 worktree。

- [ ] **Step 1: 写 `test_no_model.py`**：只用 keel 命令与写死的内容，从 `init` 走到合入主分支；论述 md 的正文可直接写，`state/`、`records/` 和生成区只经命令改；断言结束后主分支只有项目级文件，`keel trace` 收尾前无缺口。
- [ ] **Step 2: 改写规格。** **Step 3: 检查 A、B、C 通过**，提交 `feat(skills): 收尾流程与无模型验收脚本`
- [ ] **Step 4（控制者）: 段 3 Codex 差异审查到 PASS。**

---

## 段 4：迁移与清理

### Task 23: `keel migrate`

**Files:** Modify: `keellib/migrate.py`（重写）、`keel.py`、`skills/retrofit/{SKILL.md,references/version-migration.md}`、`skills/pipeline/references/realign.md`；Test: `test_migrate.py` 与夹具

**Interfaces:**
- Produces: `keel migrate --draft [--from <提交>]` 写 `.keel/migration-draft.json`（与 `keel add` 成组写入同形，另带 `old_id`、`source_text`、`date`）与 `.keel/migration-report.md`；`keel migrate --apply` 整份校验后一次写入、改写保留 md 里的旧编号。未知条目进报告，不猜。
- 两步次序、依赖与 `derived_from` 的处理、日期来源、旧编号放反引号，照设计 §6.10。历史档案一个字节不动。

- [ ] **Step 1: 建夹具**：v2 台账、3.x 台账、三种手写 md，含带手写 backlog 备份的项目。内容自造，⛔ 不抄真实项目。
- [ ] **Step 2: 写失败测试**：`test_project_then_requirement`（先项目级合入主分支，再开需求分支 `--from` 迁进行中部分，能继续加卡）；`test_new_requirement_after_project_migration`（项目级迁移合入后，从主分支另开分支，`req start` 可用）；`test_reverse_order_refused`；`test_dep_and_derived_from_split`；`test_only_01_02_can_continue`；`test_history_bytes_unchanged`；`test_apply_all_or_nothing`；`test_unmigrated_write_refused_read_ok`。
- [ ] **Step 3: 确认失败** — `python3 -m unittest test_migrate -v`。 **Step 4: 实现。**
- [ ] **Step 5: 真实副本试跑**：把本机项目复制到 `/tmp`，覆盖两种较新格式和至少三种旧写法，草稿全部跑一遍看抽取率与报告；其中每种格式至少一个走完全程：项目级 `--apply` 并合入主分支 → 开需求分支迁入进行中内容 → 收尾 → 合入主分支；带手写 backlog 备份的，最后与迁移前逐字节比较；⛔ 不动原项目，结果里不写项目名。
- [ ] **Step 6: 检查 A、B、C 通过**，提交 `feat(keel): 一次性迁移到新台账`

### Task 24: 删除清单收口

**Files:** 设计 §6.9 逐条；`skills/sync/references/archive.md`、`skills/system-design/templates/archive-rules.md`、`health-lint.py`（`--next-id`、编号规则）、`constraints.md`「编号标识与扫描」、7 份 `references/realign.md`、`devdocs-layout.json`（`size_gate` 字段与归档行的例外）、`skills/shared/scripts/checks/devdocs-drift`

- [ ] **Step 1: 逐条删除**，删前 grep 引用方并一并改。`项目里已有的 archive/` 仍登记为 `项目`、不检查。
- [ ] **Step 2: 残留** — `grep -rnE -e '--next-id|05-insights|bugfix-log|needs_review_aging|CON-|Journey|T-RF|INS-|UT-[0-9X]|E2E-[0-9X]|Given|已归档|主工作树|kind integration|size_gate' skills adapters docs/*.md README.md AGENTS.md`，只允许迁移代码、迁移说明与迁移夹具；docs 与 README 的命中留给 Task 25。
- [ ] **Step 3: 死链** — health-lint 的链接检查 blocker=0。
- [ ] **Step 4: 检查 A、B、C 通过**，提交 `refactor(keel): 删除被工具取代的规则与归档机制`

### Task 25: 文档、版本与总核对

**Files:** `README.md`、`AGENTS.md`、`docs/{workflows,architecture}.md`、`adapters/README.md`、两份 `plugin.json`、`skills/shared/constraints.md`（v35）、设计稿状态行

- [ ] **Step 1: 改文档与版本**（4.0.0）。
- [ ] **Step 2: 总核对**：把设计 §7.1 的 32 项逐条对到提交与测试，§7.2 的组件逐个对到提交，写成表放任务报告；有一项对不上就补做，不算完成。设计 §8 每条验证同样对到测试名。
- [ ] **Step 3: Task 24 的残留 grep 全仓为空**（同样的例外）。检查 A、B、C 通过，提交 `docs: M4 收口，升 4.0.0`
- [ ] **Step 4（控制者）: 需求方法试写**：用一份真实规模的需求由新上下文写成记录，另一上下文回查遗漏；另写性能、重构、迁移各一条，故意漏掉响应或「保持」，看 `verify` 能否拦下。需求原文不进仓库、不进审查材料。
- [ ] **Step 5（控制者）: 整分支 Codex 审查到 PASS。**

---

## 事项对照

| 设计 §7.1 | 任务 | 设计 §7.1 | 任务 |
|---|---|---|---|
| 1 | 2、3、9 | 17 | 7、12 |
| 2 | 3、12、13 | 18 | 13 |
| 3 | 1 | 19 | 3、9、19、21 |
| 4 | 1、24 | 20 | 20 |
| 5 | 4 | 21 | 22 |
| 6 | 5、6、8、21 | 22 | 11、19 |
| 7 | 5 | 23 | 12、19 |
| 8 | 7、10 | 24 | 23 |
| 9 | 7 | 25 | 各任务随删，24 |
| 10 | 7 | 26 | 4、5 |
| 11 | 3、15 | 27 | 7 |
| 12 | 15、16 | 28 | 11、24 |
| 13 | 3、15、18 | 29 | 5、6、12 |
| 14 | 17 | 30 | 19 |
| 15 | 12、14 | 31 | 17 |
| 16 | 14、16、18 | 32 | 3、22 |
