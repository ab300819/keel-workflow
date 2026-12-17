# 客户端适配层拆分 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 主体（`skills/`）只暴露一个不认识客户端的 `keel.py event` 接口；Claude Code / Codex / OpenCode / Pi 各在 `adapters/<client>/` 用自家机制适配。

**Architecture:** 主体新增 `keellib/events.py` + `keel.py event` 子命令，输出 `{"action","message"}`；`hooks/` 里的检查脚本去掉 Claude Code 契约后迁入 `skills/shared/scripts/checks/`，由 `event` 内部调用。每个 adapter 读本端事件 → 一次 `event` 调用 → 按本端契约交出结果。根入口文件改指 `adapters/`，删除 `hooks/`。

**Tech Stack:** Python ≥ 3.9 标准库；bash；Node（OpenCode 插件 JS、Pi 扩展 TS，本机 node v26 可直接跑 `.ts` 做测试）；git。

**Spec:** `docs/superpowers/specs/2026-12-17-client-adapters-design.md`

## Global Constraints

- python3 ≥ 3.9；不依赖 jq；⛔ 不用 `timeout(1)`（macOS 没有）。
- 失败一律静默放行：非 keel 项目、缺 python3、主体出错、主体输出不是合法 JSON，adapter 都放行且不输出。
- 主体输出格式只有一种：一行 JSON `{"action": "allow" | "block", "message": "<给模型看的文字>"}`；无话可说时不输出。
- adapter 调用前提（接口契约，唯一写在 `keellib/events.py` 模块 docstring 与 `adapters/README.md`）：项目根存在 `docs/devdocs/` 或 `skills/pipeline/scripts/health-lint.py` 之一才调用。
- 现有提示文案、冷却（drift 300s、flag-lint 120s、layout 无）、门禁判定一字不改。
- 不改 `skills/**/SKILL.md` 与 `references/` 正文；不改 `.claude/rules/` 协议路径。
- 不允许 `adapters/shared/`；adapter 之间不互相引用。
- 两份 `version`（`.claude-plugin/plugin.json`、根 `plugin.json`）升到 `3.4.0`；`package.json` 不加 `version`。
- 提交信息 Conventional Commits，中文；结尾带 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。不 push、不合并 main。

## Review Focus

1. 路径带空格、`..`、绝对/相对混用、`/tmp`→`/private/tmp` 别名：主体按现有 `edited_paths` 的归一化规则得出同一相对路径（Task 2 测试）。
2. Codex 一个补丁改多个文件、含 `*** Move to:`：每个路径都要送进主体，任一命中即拦（Task 4 测试）。
3. 主体崩溃或输出乱码：adapter 放行且无输出，不能把客户端卡死（Task 3、5、6 各一条测试）。
4. OpenCode / Pi 工具结果 `content` 是字符串或数组两种形状：追加消息后形状保持（Task 5、6 测试）。
5. 在 skill 库自身仓库（无 `docs/devdocs/`）编辑 `skills/**/*.md`：flag-lint 仍要触发（Task 2 测试 + Task 3 预筛测试）。

---

### Task 1: 检查脚本迁入主体并去掉客户端契约

**Files:**
- Create（`git mv` 自 `hooks/`）：`skills/shared/scripts/checks/devdocs-drift`、`checks/devdocs-layout`、`checks/skill-flag-lint`、`checks/test-checks.sh`（由 `hooks/test-devdocs-drift.sh` 改写）
- 本任务**不删** `hooks/` 下原文件的调用方：`hooks/hooks.json` 暂时仍指向 `hooks/` 下的旧脚本 → 用 `git cp` 语义（复制后改），旧文件留到 Task 7 删除。

**Interfaces:**
- Produces（三个脚本的新契约，Task 2 调用）：
  - `checks/devdocs-drift <root>` → stdout 纯文本一行提示或空；exit 0
  - `checks/devdocs-layout <root>` → 同上；health-lint 路径按脚本自身位置推出：`$(dirname "$0")/../../../pipeline/scripts/health-lint.py`
  - `checks/skill-flag-lint <root> <相对或绝对路径>...` → 同上；只看参数里第一个匹配 `skills/**/*.md` 的路径，不再读 stdin
- 去掉：`CLAUDE_PROJECT_DIR`、`CLAUDE_PLUGIN_ROOT`、`hookSpecificOutput` JSON 包装、`keel.py hook paths` 调用。打印的文字 = 现在 JSON 里 `additionalContext` 的值，逐字相同。

- [ ] **Step 1: 改写测试 `checks/test-checks.sh`**：保留原 8 个 drift 用例（调用改为 `bash checks/devdocs-drift "$R"`，断言子串不变）；新增 3 个：
  - `flag-lint 编辑 skills 下 md 有问题时提示`：在临时目录建 `skills/pipeline/scripts/health-lint.py`（复制真实文件）与一个含悬空 flag 的 `skills/x/SKILL.md`，`bash checks/skill-flag-lint "$R" "$R/skills/x/SKILL.md"` 输出含 `skill-lint:`
  - `flag-lint 非 skills 路径静默`：参数 `src/a.py` → 空
  - `layout 非 keel 项目静默`：空目录 → 空
  - 所有用例另断言输出不含 `hookSpecificOutput`
- [ ] **Step 2: 跑测试确认失败**：`bash skills/shared/scripts/checks/test-checks.sh` → 新脚本不存在而 FAIL
- [ ] **Step 3: 复制三个脚本到 `checks/` 并按上面契约修改**（判定、冷却、文案逻辑不动）
- [ ] **Step 4: 跑测试确认通过**：输出 `checks: 11 个用例全部通过`；`bash hooks/test-devdocs-drift.sh` 仍通过（旧文件未动）
- [ ] **Step 5: Commit** `refactor(checks): 检查脚本迁入主体，改为根目录参数 + 纯文本输出`

### Task 2: 主体中立接口 `keel.py event`

**Files:**
- Create: `skills/shared/scripts/keellib/events.py`
- Modify: `skills/shared/scripts/keel.py`（加 `event` 子命令；`hook`、`install-shim` 子命令保留到 Task 7）
- Modify: `skills/shared/scripts/keellib/install.py:34`（`UNMIGRATED` 去掉 `hookSpecificOutput` 包装，改为纯文本，文字不变）
- Test: `skills/shared/scripts/tests/test_events.py`（由 `test_hookio.py` 中判定类用例改写；`test_hookio.py` 在 Task 7 删除）

**Interfaces:**
- Consumes: Task 1 的三个 `checks/*` 脚本契约；现有 `gates.collect / apply_levels / format_findings / log_hit`、`install.install_shim`、`store.Project.find`、`store.HUMAN_ONLY`。
- Produces（Task 3–6 只依赖 CLI）：

```text
keel.py --root <root> event pre|post|session-start [--client <标签>] [--kind edit|shell] [--path P]... [--command TEXT]
stdout: 空 或 一行 {"action":"allow"|"block","message":"..."}；exit 恒为 0
```

  - `events.py`：
    - `Result = TypedDict("Result", {"action": str, "message": str})`
    - `normalize(paths: list[str], root: str) -> list[str]`（搬自 `hookio.edited_paths` 的归一化部分，去重保序）
    - `pre(project: Project, kind: str, paths: list[str], command: str, client: str) -> Result | None`：`kind == "shell"` 走 `_HUMAN_RE` 拦截；`edit` 走 K1/K2。命中 block → `{"action":"block"}`；只有 warn → `{"action":"allow","message":…}`
    - `post(root: str, project: Project | None, kind: str, paths: list[str], client: str) -> Result | None`：门禁 Post（project 非 None 时）+ `checks/devdocs-drift`（任意 kind）+ `checks/skill-flag-lint`（仅 `kind == "edit"`），消息按此顺序以 `\n` 连接；门禁 block 时 action 为 block
    - `session_start(root: str, project: Project | None, client: str) -> Result | None`：`install_shim(project, <由 keel.py 位置推出的插件根>)` 的返回 + `checks/devdocs-layout`
    - `main(root, event, kind, paths, command, client) -> int`：`Project.find` 失败时 project=None 继续跑不依赖它的检查；任何异常 → `log_error` 后静默，返回 0
  - `client` 默认 `"unknown"`，只进日志。
  - 插件根 = `os.path.abspath(os.path.join(os.path.dirname(keel.py), "..", "..", ".."))`。

- [ ] **Step 1: 写失败测试 `test_events.py`**（用 `run_keel(root, "event", …)`）：
  - `test_pre_edit_denies_state`：`event pre --kind edit --path <abs>/docs/devdocs/state/tasks/T-1.json` → `json.loads(out)["action"] == "block"`，message 含 `状态文件只能由 keel 写`
  - `test_pre_shell_human_only`：`--kind shell --command ".keel/bin/keel state accept"` → block，message 含 `另开一个终端`
  - `test_pre_shell_mention_not_denied`：`--command "git commit -m 'keel state accept'"` → 空
  - `test_normalize_aliases`：`normalize(["x/../src/a.py", "src/a.py", root + "/src/a.py"], root) == ["src/a.py"]`；含空格路径 `"src/my file.py"` 原样保留
  - `test_post_blocks_hand_edited_state`、`test_post_k3_warn_gives_message`、`test_post_clean_is_silent`：从 `test_hookio.py` 同名用例改写，断言改为 action/message
  - `test_post_runs_flag_lint_without_devdocs`：在无 `docs/devdocs/` 的临时 skill 库（同 Task 1 夹具）`event post --kind edit --path skills/x/SKILL.md` → message 含 `skill-lint:`
  - `test_post_shell_skips_flag_lint`：同夹具 `--kind shell` → 输出不含 `skill-lint:`
  - `test_session_start_writes_shim_and_layout`：已迁移项目 → `.keel/bin/keel` 存在；未迁移项目 → message 含原 `UNMIGRATED` 文字
  - `test_event_fails_open`：`mock.patch("keellib.events.pre", side_effect=RuntimeError)` → stdout 空、rc 0
  - `test_output_has_no_client_shape`：上述所有输出不含 `hookSpecificOutput`、`permissionDecision`
- [ ] **Step 2: 跑测试确认失败**：`python3 -m unittest discover -s skills/shared/scripts/tests -p 'test_events.py' -v` → FAIL（无 `event` 子命令）
- [ ] **Step 3: 实现 `events.py`，`keel.py` 注册 `event`；改 `install.UNMIGRATED`**（`hookio.py` 的 `pre/post` 暂时改为调用 `events` 再包回 Claude Code 形状，保证旧 `hooks/` 在 Task 7 前仍能工作）
- [ ] **Step 4: 跑测试确认通过**：`bash scripts/check-python.sh` → `check-python OK`；`bash hooks/test-keel-gate.sh` 仍 `8 个用例全部通过`
- [ ] **Step 5: Commit** `feat(keel): 新增客户端中立的 keel.py event 接口`

### Task 3: Claude Code adapter

**Files:**
- Create: `adapters/claude/hooks.json`、`adapters/claude/hook.py`、`adapters/claude/test.sh`

**Interfaces:**
- Consumes: Task 2 的 `keel.py event` CLI。
- `hook.py <pre|post|session-start>`：stdin 读 Claude Code payload；项目根 = `$CLAUDE_PROJECT_DIR` 或 payload `cwd` 或 `$PWD`；不满足调用前提 → 直接退出；路径取 `tool_input.file_path` / `notebook_path`；`tool_name == "Bash"` → `--kind shell --command tool_input.command`，其余 → `--kind edit`；`--client claude`；keel.py 路径 = `<hook.py 目录>/../../skills/shared/scripts/keel.py`。
- 输出映射：pre block → `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":msg}}`；post block → `{"decision":"block","reason":msg}`；allow+message → `hookSpecificOutput.additionalContext`（hookEventName 对应事件）。
- `hooks.json`：SessionStart（无 matcher）、PreToolUse 与 PostToolUse matcher `Edit|Write|MultiEdit|NotebookEdit|Bash`；command 形如 `command -v python3 >/dev/null 2>&1 || exit 0; exec python3 "${CLAUDE_PLUGIN_ROOT}/adapters/claude/hook.py" pre`，`"shell": "bash"`。

- [ ] **Step 1: 写 `adapters/claude/test.sh`**（夹具 `new_proj` 搬自 `hooks/test-keel-gate.sh`）用例：
  - Pre 拒绝 Edit 状态文件 → 含 `"permissionDecision": "deny"`
  - Pre 拦 Bash `.keel/bin/keel state accept` → 含 `另开一个终端`
  - Post 发现 Bash 改过的状态文件 → 含 `"decision": "block"`
  - Post 新增超长行 → 含 `K3`
  - Post 只改代码 → 含 `devdocs-drift`
  - 非 keel 项目静默；`PATH=/nonexistent` 下按 hooks.json 的 command 执行静默
  - 主体崩溃静默：`KEEL_PY=<一个 exit 1 并打印乱码的脚本>` 环境变量覆盖 keel.py 路径（仅测试用）→ 空输出
  - SessionStart 写出 `.keel/bin/keel`
- [ ] **Step 2: 跑确认失败**：`bash adapters/claude/test.sh`
- [ ] **Step 3: 实现 `hook.py` 与 `hooks.json`**
- [ ] **Step 4: 跑确认通过**：`claude adapter: 9 个用例全部通过`；`python3 -m json.tool adapters/claude/hooks.json >/dev/null`
- [ ] **Step 5: Commit** `feat(adapters): Claude Code adapter`

### Task 4: Codex adapter

**Files:**
- Create: `adapters/codex/hooks.json`、`adapters/codex/hook.py`、`adapters/codex/test.sh`

**Interfaces:**
- 与 Task 3 同构但独立实现（⛔ 不 import `adapters/claude`）。差异：
  - 项目根 = payload `cwd`，缺省 `$PWD`；插件根变量用 `${PLUGIN_ROOT}`
  - `tool_name == "shell"` → `--kind shell`（命令取 `tool_input.command`，若为数组则用空格连接）；`apply_patch` → 从 `tool_input` 所有字符串字段解析 `^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$`（多行），每个路径一个 `--path`
  - matcher `apply_patch|shell`；`--client codex`
  - 输出契约同 Claude Code 形状（Codex hooks 同形）

- [ ] **Step 1: 写 `adapters/codex/test.sh`**：
  - apply_patch 改 `docs/devdocs/backlog.md` → deny
  - 一个补丁 `Update File: src/a.py` + `Update File: docs/devdocs/state/tasks/T-1.json` → deny（第二个路径命中）
  - 补丁 `Update File: docs/a.md` + `Move to: docs/devdocs/state/tasks/T-1.json` → deny
  - shell 数组命令 `["bash","-lc",".keel/bin/keel state accept"]` → 含 `另开一个终端`
  - apply_patch 改代码后 Post → 含 `devdocs-drift`（设计稿 §5.2 认定的有意行为变化）
  - 非 keel 项目静默
- [ ] **Step 2: 跑确认失败**
- [ ] **Step 3: 实现**
- [ ] **Step 4: 跑确认通过**：`codex adapter: 6 个用例全部通过`
- [ ] **Step 5: Commit** `feat(adapters): Codex adapter`

### Task 5: OpenCode adapter

**Files:**
- Create（`git mv hooks/opencode-plugin.js`）：`adapters/opencode/plugin.js`
- Create: `adapters/opencode/test.mjs`
- Modify: 根 `package.json`：`main` → `./adapters/opencode/plugin.js`，description 改为「OpenCode v2 / Pi 插件入口」

**Interfaces:**
- 去掉 `runCheck`、`extractContext`、`CHECKS_*`、伪造 Claude Code payload 的逻辑；每个事件只调一次 `keel.py event`（`--client opencode`）。
- 路径：`edit/write` 取 `input.filePath || input.path`；`patch` 解析 `input.patchText` 补丁头（同 Task 4 正则，独立实现）；`shell` → `--kind shell --command input.command`。
- 调用前提预筛同全局约束；`SKILLS_DIR`、`KEEL` 改为 `../../skills/…`。
- `setup` 里调一次 `event session-start`，有 message 时 OpenCode 无注入通道 → 丢弃（与现状一致：现在 SessionStart 在 OpenCode 未接）。
- pre block → `throw new Error(message)`；post 的 message（含 block）追加进 `event.result.content`，字符串与数组两种形状各自保持。
- skill 名仍填裸名（前缀在 Task 8 决定）。

- [ ] **Step 1: 写 `test.mjs`**（`node adapters/opencode/test.mjs`，假 ctx 记录注册的 hook；用临时 keel 项目真实调用主体）：
  - 注册的 skill 数 = `skills/*/SKILL.md` 数，且不含 `shared`
  - `execute.before` patch 改状态文件 → 抛错，message 含 `状态文件只能由 keel 写`
  - `execute.after` 结果 content 为字符串 → 追加后仍为字符串且含 `devdocs-drift`
  - content 为数组 → 追加一项 `{type:"text"}`
  - 主体崩溃（`KEEL_PY` 覆盖）→ before 不抛、after 不改结果
- [ ] **Step 2: 跑确认失败**
- [ ] **Step 3: 改写 `plugin.js`**
- [ ] **Step 4: 跑确认通过**：`node --check adapters/opencode/plugin.js && node adapters/opencode/test.mjs` → `opencode adapter: 5 个用例全部通过`
- [ ] **Step 5: Commit** `refactor(adapters): OpenCode adapter 改为只调 keel.py event`

### Task 6: Pi adapter

**Files:**
- Create: `adapters/pi/extension.ts`、`adapters/pi/test.mjs`
- Modify: 根 `package.json` 加 `"pi": {"skills": ["./skills"], "extensions": ["./adapters/pi/extension.ts"]}`

**Interfaces:**
- `export default function (pi: any): void`；⛔ 不 import `@earendil-works/pi-coding-agent`（宿主提供，且让测试可用假 pi 对象跑）。只用 node 内置模块。
- `pi.on("tool_call")`：`toolName` 为 `edit`/`write` → `--kind edit --path input.path`；`bash` → `--kind shell --command input.command`；block → `return { block: true, reason: message }`。
- `pi.on("tool_result")`：同映射调 `event post`；有 message → 返回 `{ content: [...event.content, {type:"text", text: message}] }`。
- 会话开始：`pi.on("session_start")` 调 `event session-start`；message 用 Pi 文档中能让模型读到的注入方式（实现者按 `docs/extensions.md` 选 `before_agent_start` 或 `pi.sendMessage`，在文件头注释写明依据的文档段落）。
- 项目根 = `ctx.cwd`（若无则 `process.cwd()`）；`--client pi`。

- [ ] **Step 1: 写 `test.mjs`**（`node adapters/pi/test.mjs`，动态 import `.ts`；假 pi 收集 `on` 注册）：
  - `tool_call` edit 状态文件 → 返回 `{block:true}`，reason 含 `状态文件只能由 keel 写`
  - `tool_call` bash `.keel/bin/keel state accept` → block
  - `tool_result` edit 代码 → content 末项含 `devdocs-drift`
  - 非 keel 项目 → `tool_call` 返回 undefined
  - 主体崩溃 → 不拦、不改
- [ ] **Step 2: 跑确认失败**
- [ ] **Step 3: 实现**
- [ ] **Step 4: 跑确认通过**：`pi adapter: 5 个用例全部通过`
- [ ] **Step 5: Commit** `feat(adapters): 新增 Pi adapter`

### Task 7: 切换根入口、删除旧适配层、边界检查、文档与版本

**Files:**
- Modify: `.claude-plugin/plugin.json`（加 `"hooks": "./adapters/claude/hooks.json"`，version 3.4.0）、根 `plugin.json`（`extensions.com.openai.hooks` → `./adapters/codex/hooks.json`，version 3.4.0）
- Delete: `hooks/`（整个目录，含 `test-*.sh`）、`skills/shared/scripts/keellib/hookio.py`、`tests/test_hookio.py` 中已迁走的用例（git-hook / install-shim 相关用例移入 `test_events.py` 或现有合适的测试文件，不得丢）；`keel.py` 的 `hook`、`install-shim` 子命令；`hookio.log_error` 移到 `events.py`
- Create: `scripts/check-adapters.sh`、`adapters/README.md`（由 `hooks/README.md` 迁入：各端入口表改新路径 + Pi 行、调用前提契约、已知漏口、分发链路三级滞后说明、状态记录）
- Modify: `AGENTS.md`（架构与分发表、「三端共用…」改为设计稿 §5.6 的表述、验证命令）、`README.md`（链接、Pi 安装 `pi install git:github.com/ab300819/keel-workflow`）、`docs/architecture.md:237-239`（`hooks/keel-gate` → adapters，加本决策链接）

**Interfaces:**
- `scripts/check-adapters.sh`：exit 0/1，失败时逐条打印 `文件:行: 原因`。规则（设计稿 §5.4）：
  1. `skills/*/scripts/` 下（排除 `tests/`、`fixtures/`、`checks/test-*.sh`）`grep -niE 'adapters/|claude|codex|opencode|\bpi\b|\bagy\b|CLAUDE_|PLUGIN_ROOT'`，再滤掉含 `.claude/rules/` 的行 → 须无输出
  2. `adapters/<x>/` 内 `grep -n 'adapters/'` 只允许出现 `adapters/<x>/` 自身
  3. `adapters/` 顶层只允许 `README.md` 与 `claude codex opencode pi` 四个目录
- AGENTS.md 验证段改为：改 `adapters/` 或 `checks/` 后跑 `bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh` 及对应 `adapters/<client>/test.*`。

- [ ] **Step 1: 写 `check-adapters.sh` 并先在当前树上跑**：预期 FAIL，列出 `hookio.py` 等现存违规（证明检查有效）
- [ ] **Step 2: 删除旧层、切换入口、迁移剩余测试**
- [ ] **Step 3: 跑全量验证**：
  - `bash scripts/check-adapters.sh` → `check-adapters OK`
  - `bash scripts/check-python.sh` → `check-python OK`
  - `bash skills/shared/scripts/checks/test-checks.sh`、`bash adapters/claude/test.sh`、`bash adapters/codex/test.sh`、`node adapters/opencode/test.mjs`、`node adapters/pi/test.mjs` 全部通过
  - `grep -rn 'hooks/' AGENTS.md README.md docs/architecture.md .claude-plugin plugin.json package.json adapters` → 无指向已删 `hooks/` 的引用
  - 四份入口里每个路径 `test -e` 存在
  - `git diff --check` 无输出
- [ ] **Step 4: Commit** `refactor(adapters): 根入口切到 adapters/，删除 hooks/ 共用适配层，版本升到 3.4.0`

### Task 8: 真实客户端实测 + OpenCode `keel:` 前缀

用户本机 `~/.config/opencode/skills/` 的旧软链已于 2026-12-17 清理，OpenCode 实测不再被遮挡。⛔ Step 1、2 会改用户本机的 OpenCode / Pi 插件安装，执行前须逐项征得用户同意；不同意则跳过并在交付时说明未实测。

- [ ] **Step 1: OpenCode 前缀实测**：本地以 worktree 路径安装插件（或 `opencode plugin add` 指向本地路径，按 OpenCode v2 文档），把 `plugin.js` 注册的 `name` 临时改为 `` `keel:${dir.name}` ``；在一个临时 keel 项目里 ① 确认 skill 列表显示 `keel:` 前缀 ② 调用 `keel:pipeline`，观察其正文里的裸名委托（如 `/agent-memory`）能否被解析加载。能 → 保留改动；不能 → 回退裸名，在 `adapters/README.md` 记录实测现象与日期
- [ ] **Step 2: Pi 实测**：`pi install ./`（本地路径）→ 新会话确认 `/skill:pipeline` 可用、在临时 keel 项目里让模型改状态文件被拦、改代码后看到 drift 提示；实测后 `pi remove` 还原
- [ ] **Step 3: Claude Code 实测**：需要用户在新会话装本地版本后验证 SessionStart 垫片、Pre 拦截、Post 提示三项；本会话只准备好步骤清单，不改用户的插件安装
- [ ] **Step 4: Codex**：改 hooks 路径后须在 `/hooks` 重新信任；列为交付说明，未实测则明说
- [ ] **Step 5: 把实测结果写进 `adapters/README.md` § 状态，Commit** `docs(adapters): 记录各端实测结果`
