# M5 自动触发 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 项目交给 keel 之后，用户不用记 skill、不用自己触发；没用 keel 的项目问一次就记住；派活和外审不绑定某个工具。

**Architecture:** `keellib/stage.py` 算阶段（`keel next`），`keellib/prefs.py` 记普通项目的选择（`keel use`），`events.session_start` 用这两者拼会话开始提示，五端 adapter 只转达。pipeline 删掉已由工具算的规则；委托和外审的规则各收成一条，不点名调度工具。

**Tech Stack:** Python ≥ 3.9 标准库、bash、Node（OpenCode / Pi 适配层）、Markdown 规格。

**Spec:** `docs/superpowers/specs/2026-12-24-m5-auto-trigger-design.md`（下称「设计」）。执行者读自己任务引用的章节。

## Global Constraints

- 在分支 `feat/m5-auto-trigger` 上做，⛔ 不 push；全部通过后才本地合并到 `main`。
- `keel next` 只读：不加锁、不写文件，`git` 调用带 `--no-optional-locks`（`store._git` 没带的在调用处加）。
- 主体代码（`skills/*/scripts`）不出现客户端名，由 `scripts/check-adapters.sh` 检查；提示里的 `CLAUDE.md` 用行内标记 `check-adapters: allow`。skill 前缀由 adapter 传入。
- 会话开始提示的文字照设计第 6 节的表逐字使用。
- 任何一步算不出来都不影响会话启动：沿用 `events.log_error`，其余提示照给。
- 测试的 `XDG_CONFIG_HOME` 一律指向临时空目录，⛔ 不碰用户的真实文件。
- 一条规则只写一处；改规格前先 grep 复述。分发内容不写真实项目名，不写调度产品名（adversarial-review 自己的 hcom 通道除外）。
- SKILL.md ≤ 500 行、正文 ≤ 24000 字节。
- 中间不升版本；Task 7 一次升到 `4.1.0`，`constraints.md` 的 `spec_version` 在 Task 5 升 v36。
- 提交用 Conventional Commits，结尾 `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`。
- **检查 A**（每个任务）：`bash scripts/check-python.sh`、`git diff --check`。
- **检查 B**（Task 3、4、7，互不依赖，同时跑）：`bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh`、`bash adapters/claude/test.sh`、`bash adapters/codex/test.sh`、`bash adapters/agy/test.sh`、`node adapters/opencode/test.mjs`、`node adapters/pi/test.mjs`。七条命令各自取退出码。
- **检查 C**（Task 5～7）：`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`，blocker = 0。

## Review Focus

设计没点明、最可能咬到人的输入，测试写在括号里的任务中：

1. 01 或 02 的必填章节标记被改坏：`keel next` 不报错、不当成「空章节」，阶段照其余条件判（Task 1）。
2. 仓库有几百个本地分支：在主分支上跑 `keel next` 只多一次 `git cat-file --batch`，不逐分支起进程（Task 2）。
3. 游离 HEAD，或仓库还没有第一次提交：命令给出阶段或原有报错，不抛内部错误（Task 2）。
4. `projects.json` 是指向 dotfiles 仓库的符号链接：写入后链接还在（Task 3）。
5. 在项目的子目录里开会话：普通项目照样会问，记录仍落在主检出的路径上（Task 3）。

## 文件

| 文件 | 职责 |
|---|---|
| 新建 `skills/shared/scripts/keellib/stage.py` | 阶段判定、现场事实 |
| 新建 `skills/shared/scripts/keellib/prefs.py` | 读写普通项目的选择 |
| 改 `keel.py`、`keellib/events.py` | `next` / `use` 命令；会话开始提示 |
| 新建 `tests/test_stage.py`、`tests/test_prefs.py`，改 `tests/test_events.py` | 自测 |
| 改 `adapters/*` | 放开 session-start；OpenCode 接 context hook |
| 改 `skills/**` 规格 | Task 5、6 |

---

### Task 1: 阶段判定（需求分支上）

设计 5、5.1 第 5～16 行、5.2。

**Files:**
- Create: `skills/shared/scripts/keellib/stage.py`、`skills/shared/scripts/tests/test_stage.py`
- Modify: `skills/shared/scripts/keel.py`

**Interfaces:**
- Consumes: `records.load(project, kind)`、`trace.gaps_of(recs, cancelled=True)`、`doc.check_text(project, rel, text)`、`store.STATE_META`
- Produces:
  ```python
  class Stage(NamedTuple):
      row: int             # 设计 5.1 的行号，供测试
      name: str            # 如「需求澄清」
      facts: list[str]     # 命中这一行的依据
      advice: str
  def decide(project: Project) -> Stage
  def headline(project: Project) -> str      # 「阶段：…（需求「标题」，分支 …）」
  def lines(project: Project) -> list[str]   # keel next 的全部输出
  ```

- [ ] **Step 1: 写失败测试** `StageTest`，夹具用 `helpers.make_project` / `start_requirement` / `add_card` / `add_record`，断言 `decide(p).row` 与 `advice` 里的关键词。每行一条，名字 `test_row_05` … `test_row_16`；另加：

  ```python
  def test_empty_requirements_section_never_pushes_design(self):
      out = "\n".join(stage.lines(p))          # 01 有空的必填章节，已有 REQ/AC
      self.assertEqual(stage.decide(p).row, 11)
      for word in ("system-design", "用例设计", "任务卡"):
          self.assertNotIn(word, out)
  def test_brief_card_needs_no_docs(self): ...        # 「简短契约：」→ 不要 01、02，仍要用例（row 14）
  def test_light_entry_card_needs_nothing(self): ...  # 「简短契约（轻量入口）：」待开发 → row 8；完成后 → row 16
  def test_cancelled_card_settles_its_ac(self): ...   # 唯一 AC 的卡已取消 → 不报缺用例、缺卡（row 15）
  def test_derived_card_needs_no_release(self): ...   # derived_from 的待开发卡 → row 8
  def test_broken_section_marker_is_not_empty(self): ... # 删掉 01 的章节标记 → 不抛错，不进 row 11
  def test_read_only(self): ...  # 跑前后 git status --porcelain --ignored 与 .keel/ 各文件的内容、mtime 相同
  ```

- [ ] **Step 2: 运行，确认失败**

  `cd skills/shared/scripts/tests && python3 -m unittest test_stage` → `ModuleNotFoundError` 或 `ImportError: stage`

- [ ] **Step 3: 实现 `stage.py`**

  记录一次读完，读不出的抛 `KeelError(…, 3)`，沿用 `trace._load` 的说法。空章节只认 `check_text` 警告里「必填章节「X」还是空的」这一种，⛔ 不另写判据。「简短契约」两种开头定义为本模块常量，按长的先判。每类列 5 个编号，余下写「另有 N 个」。

- [ ] **Step 4: `keel.py` 加子命令 `next`**

  无参数；先 `project.require_writable()`（未初始化、未迁移退出 3，沿用现有文字），再逐行打印 `stage.lines(project)`，退出 0。

- [ ] **Step 5: 测试通过，跑检查 A，提交** `feat(keel): keel next 按台账算当前阶段`

### Task 2: 不在需求分支时的阶段与现场事实

设计 5.1 第 1～4 行、5.3。

**Files:**
- Modify: `keellib/stage.py`、`tests/test_stage.py`、`keellib/tasks.py`（进度内容拆出共用）

**Interfaces:**
- Consumes: Task 1 的 `Stage` / `decide` / `lines`；`store.main_refs`、`store.ledger_worktree`、`store.branch_worktree`、`store.contents`、`req._abandoned_log`
- Produces:
  ```python
  # tasks.py：progress_line 与 stage 共用，progress_line 的输出不变
  def progress_parts(project: Project, limit: int) -> list[str]   # 每类最多列几个编号：进度行 3，keel next 5
  # stage.py
  class Active(NamedTuple):
      title: str
      branch: str
      worktree: str | None
  def active_requirements(project: Project) -> list[Active]   # 别的本地分支上进行中的需求
  ```

- [ ] **Step 1: 写失败测试**

  `test_row_01`～`test_row_04`；`active_requirements` 四条：普通需求分支列出；从它派生的子工作树分支不列；已 `req abandon` 的不列；`meta.json` 坏的跳过不抛错。现场事实每条一个断言：待确认问题带编号和问题；`parked` 暂缓项；待修复 BUG；有没有 `readiness-report.md` / `verify-report.md`；「没有填实现位置」只在 row 16 列。另加：

  ```python
  def test_many_branches_one_batch(self):       # 60 个分支
      with mock.patch.object(store, "_git", wraps=store._git) as g:
          stage.active_requirements(p)
      batches = [c for c in g.call_args_list if c.args[1:3] == ("cat-file", "--batch")]
      self.assertEqual(len(batches), 1)
      for name in names:                         # 60 个分支名
          self.assertIn(f"{name}:docs/devdocs/state/meta.json", batches[0].kwargs["stdin"].decode())
  def test_closed_on_origin_main_only(self): ... # 收尾提交只进了 origin/main，本地 main 落后 → row 3，不是 row 2
  def test_detached_head_and_unborn_branch(self): ...   # 退出码 0 或 3，stderr 不含「内部错误」
  ```

- [ ] **Step 2: 运行，确认失败**
- [ ] **Step 3: 实现**

  分支用一次 `for-each-ref refs/heads` 取名字，再一次批量读各分支的 `state/meta.json`；只对 `branch` 等于自己分支名的查放弃日志。第 2 行：`git log -1 --diff-filter=D --format=%h HEAD --not <store.main_refs 的全部引用> -- docs/devdocs/state/meta.json` 有输出；一个主分支引用都没有时不命中。`headline` 不调用 `active_requirements`，会话启动才不受分支数影响。

- [ ] **Step 4: 测试通过，跑检查 A，提交** `feat(keel): keel next 列现场事实与别处进行中的需求`

### Task 3: `keel use` 与会话开始提示

设计 6、6.1。

**Files:**
- Create: `keellib/prefs.py`、`tests/test_prefs.py`
- Modify: `keel.py`、`keellib/events.py`、`tests/test_events.py`、`tests/helpers.py`（`CLEAN_ENV` 的 `XDG_CONFIG_HOME` 指向临时空目录）

**Interfaces:**
- Consumes: `stage.headline`、`stage.decide`、`store.main_checkout`
- Produces:
  ```python
  # prefs.py
  def path() -> str                                   # ${XDG_CONFIG_HOME:-~/.config}/keel/projects.json
  def read(project: Project) -> str | None            # "yes" | "no" | None；文件坏了抛 KeelError(…, 3)
  def write(project: Project, choice: str) -> None    # 文件坏了同样抛错，不覆盖
  # 命令行
  # keel use            → 打印 yes / no / 没有记录
  # keel use yes|no
  # keel event session-start --skill-prefix keel:     （缺省为空串；pre / post 不用）
  ```

- [ ] **Step 1: 写失败测试**

  `test_prefs.py`：文件不存在读到 `None`，首次写会创建目录；从子工作树写、在主检出读得到；两个项目互不影响；坏 JSON 和顶层不是对象时 `use yes` 退出 3、stderr 含文件路径、文件字节不变；`projects.json` 是符号链接时写完仍是链接。

  `test_events.py`：设计第 6 节表的每一行一条，新增的提示段逐字比较（阶段行只断言开头），再断言原有提示（进度、补装钩子等）排在它后面。两条旧测试 `test_session_start_reports_leaked_state`、`test_session_start_reports_dangling_adr` 里的 `start_msg(root) == ""`，改成断言各自的告警没有出现。另加：

  ```python
  def test_plain_project_corrupt_prefs_is_silent(self): ...
  def test_plain_project_from_subdirectory(self): ...        # --root 给子目录，提示里的 --root 是仓库根
  def test_skill_prefix(self): ...                           # 给 keel: 时是 `keel:pipeline`，不给是 `pipeline`
  def test_stage_line_omitted_when_unreadable(self): ...     # 台账有坏文件：没有阶段行，路由那句仍在
  def test_submodule_of_keel_project_is_silent(self): ...
  def test_non_git_directory_is_silent(self): ...
  ```

- [ ] **Step 2: 运行，确认失败**
- [ ] **Step 3: 实现**

  写入先写同目录临时文件再 `os.replace`，目标取 `os.path.realpath`。不加锁，注释写明：`shortcut: 两个会话同时写会丢一条，丢了只是再问一次；有人碰到再加锁`。普通项目那条路径不读台账文件、不跑 `checks/`。插件仓自身用现有前提文件 `skills/pipeline/scripts/health-lint.py` 认；子模块用 `git rev-parse --show-superproject-working-tree` 的结果下有没有 `docs/devdocs/` 认。提示里的 `keel.py` 路径和项目根用 `shlex.quote`。

- [ ] **Step 4: 量耗时**

  普通项目上 `keel.py event session-start` 连跑 10 次取中位数，写进任务报告；超过 0.3 秒先优化再往下。

- [ ] **Step 5: 测试通过，跑检查 A、B，提交** `feat(keel): 会话开始提示 keel 接手，普通项目问一次并记住`

### Task 4: 五端接入

设计 7。

**Files:**
- Modify: `adapters/{claude,codex,agy}/hook.py`、`adapters/pi/extension.ts`、`adapters/opencode/plugin.js`、各端 `test.*`、`adapters/README.md`

**Interfaces:**
- Consumes: `keel.py event session-start --client <端> [--skill-prefix keel:]`
- Produces: 无

- [ ] **Step 1: 写失败测试**

  五端各加「普通项目 session-start 有询问那句」「普通项目 pre / post 仍静默」，测试进程设临时 `XDG_CONFIG_HOME`。Claude Code、Codex、OpenCode 断言 `keel:pipeline`；Pi、agy 断言没有 `keel:`。OpenCode 另加：同一 `sessionID` 触发两次 context → 主体只被调一次、两次追加的文字相同；两个 `sessionID` → 各调一次；`ctx.session` 不存在 → `setup` 不抛错。

- [ ] **Step 2: 运行各端测试，确认失败**
- [ ] **Step 3: 实现**

  「有 `docs/devdocs/` 才调用」只对 pre / post 生效。Claude Code、Codex、OpenCode 传 `--skill-prefix keel:`。OpenCode：`ctx.session?.hook?.("context", …)`，按 `event.sessionID` 缓存 session-start 的 Promise，有文字就 `event.system.push({ type: "text", text })`；`setup` 里原有的调用保留。

- [ ] **Step 4: 改 `adapters/README.md`**：调用前提、各端表、检查项表加「keel 接手与询问」、漏口第 5 条改成「旧版没有 context hook 时收不到提示」。
- [ ] **Step 5: 跑检查 A、B，提交** `feat(adapters): 五端都送达会话开始提示`

### Task 5: pipeline 精简与委托规则

设计 8.1、9（pipeline、constraints 两项）。

**Files:**
- Modify: `skills/pipeline/SKILL.md`、`skills/pipeline/references/full-mode-steps.md`、`skills/shared/constraints.md`、`skills/bugfix/SKILL.md`、`skills/retrofit/SKILL.md`、`skills/retrofit/references/{version-migration,new-project-retrofit}.md`、`skills/dev-flow/SKILL.md`、`skills/{dev-workflow,backlog,board}/SKILL.md`（协议索引一行）、`skills/dev-workflow/references/executor-mode.md`、`docs/architecture.md`、`AGENTS.md`

**Interfaces:**
- Consumes: `keel next`、`keel use`
- Produces: constraints §3 标题「## 3. 委托规则」；`task/delegation-scope` 是「怎么算合格的委托」的唯一写处

- [ ] **Step 1: 记基线**：`wc -c skills/pipeline/SKILL.md`；`grep -rn "Task tool\|用 Task\|Task 委托\|Task: /\|Task 启动" skills AGENTS.md docs/architecture.md`，结果写进任务报告。
- [ ] **Step 2: 改 pipeline**：照设计第 9 节 pipeline 各条。删规则前逐条对照设计 5.1、5.2，工具没接住的不删，写进报告。
- [ ] **Step 3: 改 constraints**：`task/delegation-scope` 按 8.1 五条重写；`keel/read`、`keel/shim`、`parallel/context` 照第 9 节；`spec_version` 升 v36，同步改复述版本号的地方（grep `v35`）。
- [ ] **Step 4: 改其余文件**：写成「委托 `/agent-memory`」这类，不再点名 `Task`；frontmatter 的 `allowed-tools` 不动。「只传摘要」「不读完整产出」这类限制写明只在派出去时适用，三处：pipeline「委托与衔接」、`full-mode-steps.md` 末尾、bugfix 复杂修复末段。
- [ ] **Step 5: 核对**
  - Step 1 的 grep 只剩 `allowed-tools` 与 adversarial-review 自己的通道。
  - `grep -rniE "paseo|hcom" skills` 只剩 adversarial-review。
  - 按「没有派活工具」走一遍 pipeline 的 feature 和 bugfix 的复杂修复：确认都已得到、各步都成功时，当前会话能读上一步产物往下做，到需要独立验收或审查时停；原有的确认点和 `partial` 照旧会停。
  - pipeline 比基线小；被删标题没有残留锚点引用。
- [ ] **Step 6: 跑检查 A、C，提交** `refactor(pipeline): 阶段判断交给 keel next，委托不点名工具`

### Task 6: 外审不写死渠道

设计 8.2。

**Files:**
- Modify: `skills/adversarial-review/SKILL.md`（联动表）、`skills/adversarial-review/references/external-reviewer-integration.md`、`skills/dev-workflow/references/{verification-flow,executor-mode,auto-mode}.md`、`skills/dev-flow/SKILL.md`（仅当它复述了选择规则）

**Interfaces:**
- Consumes: 无
- Produces: L2 键 `author_models`（列表，取代 `host_model`）；`reviewer` 可写指定审查方的名称；交卡字段「实际用的模型」

- [ ] **Step 1: 照 8.2 改**「选外审方」、开头的模式说明、范围声明、调度契约第 2 条、L2 样例和真值表里「同族」的说法；agy 模型选取只在 embedded-headless 时按作者模型排除。
- [ ] **Step 2: 改消费方**：verification-flow「谁审」和 adversarial-review 联动表只引用「选外审方」；verification-flow 结果表、auto-mode 的「交回不合 L2」改成「交回的内容缺结论或依据」；executor-mode 交卡字段表加一行。
- [ ] **Step 3: 核对**：`grep -rn "host_model\|与宿主不同\|与宿主异族\|与宿主同族\|不合 L2" skills` 为 0；交互式交叉验证的条文没有改动。
- [ ] **Step 4: 跑检查 A、C，提交** `refactor(review): 组审查按作者模型选外审方，可用指定的审查方`

### Task 7: 文档、版本、实测

设计 9（README、版本）、10。

**Files:**
- Modify: `README.md`、`.claude-plugin/plugin.json`、`plugin.json`、设计稿状态行

- [ ] **Step 1: README** 写明普通项目会问一次、选择记在哪、怎么改；两份 manifest 升 `4.1.0`。
- [ ] **Step 2: 跑检查 A、B、C 全部。**
- [ ] **Step 3: Claude Code 实测**：设计 10 的第 4、5、9、10 项，用 `/tmp` 下的样例项目和插件副本；每项记命令、次数、结果，如实写没达到的。
- [ ] **Step 4: 其余四端**：隔离安装，核对提示进了请求；⛔ 不读取或复制用户的登录凭据。没试模型行为的写明。
- [ ] **Step 5: 提交** `docs: M5 使用说明，升 4.1.0`
- [ ] **Step 6: Codex 审整个分支**：`codex exec -s read-only "<任务>" < /dev/null`，修完复审到 PASS；然后问用户是否合入本地 `main`。
