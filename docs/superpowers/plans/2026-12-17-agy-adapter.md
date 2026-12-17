# agy adapter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新增 `adapters/agy/`，用安装脚本把插件文件与 `skills/` 复制进临时目录后 `agy plugin install`；另给 health-lint 加 SKILL.md 正文 24000 字节上限检查。

**Architecture:** 与其他四端相同：`hook.py` 读 agy payload → 一次 `keel.py event` → 按 agy 契约输出。agy 运行时不跟随软链，所以由 `install.sh` 生成真实拷贝。主体零改动（health-lint 规则除外，它是 skill 库自检脚本）。

**Tech Stack:** Python ≥ 3.9 标准库；POSIX sh / bash；agy 1.5.32 CLI。

**Spec:** `docs/superpowers/specs/2026-12-17-client-adapters-design.md` §6（agy），§5（共用契约）

## Global Constraints

- 主体 CLI：`python3 <插件根>/skills/shared/scripts/keel.py --root <root> event pre|post|session-start [--client agy] [--kind edit|shell] [--path=P]... [--command=T]` → 空或一行 `{"action","message"}`，exit 0。
- 调用前提：项目根存在 `docs/devdocs/` 或 `skills/pipeline/scripts/health-lint.py` 之一才调用。
- agy 输出必须是合法 JSON，未知键会让整份输出作废；无话可说输出 `{}`；任何错误输出 `{}` 并 exit 0。
- 不改 `skills/**/SKILL.md` 与 `skills/**/references/**`；不引用其他 adapter；不新增第三份 `version` 字段。
- 不改用户本机 agy 配置；真实安装只在 Task 4，且须用户逐次同意。
- 提交 Conventional Commits，中文，结尾 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`；不 push。

## Review Focus

1. agy payload 键是 camelCase 且工具参数是 PascalCase（`Path`、`CommandLine`）：写错大小写会静默放行（Task 1 用实测形状测试）。
2. PostToolUse 的 `result` 缺失或非字符串：`overwriteResult` 不能变成 `"None\n\n…"` 或抛错（Task 1 测试）。
3. 重装：已装旧版时再跑 `install.sh` 要得到新版而不是报错退出（Task 2 测试）。
4. 暂存目录必须是真实文件，不含任何软链（Task 2 测试）。
5. 版本号注入失败（读不到 `.claude-plugin/plugin.json`）时 `install.sh` 必须失败退出，不能装一个无版本的插件（Task 2 测试）。

---

### Task 1: agy hook adapter

**Files:**
- Create: `adapters/agy/plugin.json`、`adapters/agy/hooks.json`、`adapters/agy/hook.py`、`adapters/agy/test.sh`
- Modify: `scripts/check-adapters.sh`（规则 3 允许 `agy`）

**Interfaces:**
- `plugin.json`：`{"name": "keel", "description": …, "author": {"name": "ab300819", "url": "https://github.com/ab300819"}, "homepage": "https://github.com/ab300819/keel-workflow"}`，⛔ 不写 `version`。
- `hooks.json`：顶层一个具名 hook `"keel"`；`SessionStart` 为扁平列表 `[{"command": "python3 ./hook.py session-start"}]`；`PreToolUse` / `PostToolUse` 为分组 `[{"matcher": "write_file|edit_file|run_command", "hooks": [{"command": "python3 ./hook.py pre"}]}]`（post 同理）。
- `hook.py <pre|post|session-start>`：
  - root = payload `cwd`，缺省 `os.getcwd()`；预筛不过 → 输出 `{}`。
  - keel.py = `$PLUGIN_ROOT/skills/shared/scripts/keel.py`，缺省 `<hook.py 目录>/skills/shared/scripts/keel.py`；`KEEL_PY` 环境变量覆盖（仅测试）。subprocess `timeout=30`。
  - `toolCall.name` 为 `run_command` → `--kind shell --command=<args.CommandLine>`；其余 → `--kind edit --path=<args.Path>`；`--client agy`。
  - 映射：pre `block` → `{"decision":"deny","reason":msg}`；pre allow 带 message → `{}`；post 有 message（含 block）→ `{"overwriteResult": result + "\n\n" + msg}`，`result` 非字符串时按 `""`；session-start 有 message → `{"injectSteps":[{"systemMessage":{"systemMessage":msg}}]}`；其余 `{}`。

- [ ] **Step 1: 写 `adapters/agy/test.sh`**（夹具 `new_proj` 照 `adapters/codex/test.sh` 的写法独立实现；payload 用实测形状 `{"hookEventName":…,"cwd":R,"toolCall":{"name":…,"args":{…}},"result":"Made 1 replacement…"}`）：
  - pre `write_file` `Path=<R>/docs/devdocs/state/tasks/T-1.json` → `"decision": "deny"` 且含 `状态文件只能由 keel 写`
  - pre `run_command` `CommandLine=.keel/bin/keel state accept` → deny 且含 `另开一个终端`
  - post `edit_file` 改 `src/a.py`（先真改文件）→ `overwriteResult` 以原 `result` 开头且含 `devdocs-drift`
  - post 无 `result` 字段 → `overwriteResult` 不含 `None`
  - session-start 未迁移项目（`04-dev-tasks.md` 写 `spec_version: tasks.v2`）→ `injectSteps` 含 `尚未迁移`
  - 非 keel 项目 → 输出恰为 `{}`
  - 主体崩溃（`KEEL_PY` 指向 exit 1 的脚本）→ 输出恰为 `{}`、exit 0
  - 每条输出都能被 `json.loads` 解析
- [ ] **Step 2: 跑确认失败**：`bash adapters/agy/test.sh`
- [ ] **Step 3: 实现四个文件，改 check-adapters 规则 3**
- [ ] **Step 4: 跑确认通过**：`agy adapter: 8 个用例全部通过`；`bash scripts/check-adapters.sh` → OK；`python3 -m json.tool` 两份 json 通过
- [ ] **Step 5: Commit** `feat(adapters): 新增 agy adapter`

### Task 2: agy 安装脚本 + 文档

**Files:**
- Create: `adapters/agy/install.sh`
- Modify: `adapters/agy/test.sh`（加安装用例）、`adapters/README.md`、`AGENTS.md`、`README.md`

**Interfaces:**
- `bash adapters/agy/install.sh`（从任意目录运行，按脚本位置找仓库根）：
  1. `mktemp -d` 下建 `keel/`；复制 `plugin.json`、`hooks.json`、`hook.py`；`cp -RL skills` 并删除所有 `tests/` 目录与 `__pycache__`。
  2. 用 python3 读 `.claude-plugin/plugin.json` 的 `version` 写进暂存 `plugin.json`；读不到 → 打印原因、exit 1。
  3. `agy plugin validate <暂存>` 失败 → exit 1。
  4. 若 `agy plugin list --json` 里已有 `keel` → 先 `agy plugin uninstall keel`；再 `agy plugin install <暂存>`；结束删暂存目录（trap）。
  5. 成功打印一行：已安装版本 + 卸载命令 `agy plugin uninstall keel`。
- 文档：
  - `adapters/README.md`：入口表加 agy 行（入口 = `adapters/agy/install.sh`；机制 = 插件目录 `hooks.json`，SessionStart / PreToolUse / PostToolUse；拦截 = `decision: deny`；提示 = `overwriteResult` 追加 / `injectSteps`）；已知漏口加三条：运行时不跟随软链故需安装脚本、更新须重跑；SKILL.md 正文只加载前 24000 字节；Post 无拦截通道。
  - `AGENTS.md` 分发表加 agy 行：`adapters/agy/`，克隆仓库后 `bash adapters/agy/install.sh`，更新拉代码后重跑；调用形式待 Task 4 实测后填。验证段加 `bash adapters/agy/test.sh`；「SKILL.md ≤ 500 行」处补「正文 ≤ 24000 字节（agy 加载上限，health-lint `skill/size-cap` 检查）」。
  - `README.md` 安装段加 agy。

- [ ] **Step 1: 在 `test.sh` 加安装用例**（`HOME=$(mktemp -d)` 隔离，用户真实配置不受影响）：
  - 跑 `install.sh` exit 0；`$HOME/.gemini/config/plugins/` 下出现插件目录，含 `skills/pipeline/SKILL.md` 真实文件
  - `find <插件目录> -type l` 无输出
  - 插件 `plugin.json` 的 `version` == `.claude-plugin/plugin.json` 的 `version`
  - 再跑一次 `install.sh` 仍 exit 0（重装）
  - 把 `.claude-plugin/plugin.json` 路径通过 `KEEL_MANIFEST` 环境变量（仅测试）指到不存在的文件 → exit 非 0，且没有新装插件
- [ ] **Step 2: 跑确认失败**
- [ ] **Step 3: 实现 `install.sh`，改三份文档**
- [ ] **Step 4: 跑确认通过**：`agy adapter: 13 个用例全部通过`；`git diff --check`
- [ ] **Step 5: Commit** `feat(adapters): agy 安装脚本，文档登记 agy`

### Task 3: health-lint 正文 24000 字节上限

**Files:**
- Modify: `skills/pipeline/scripts/health-lint.py`（`scan_skill_repo` 与 selftest）

**Interfaces:**
- 常量 `SKILL_BODY_BYTES_CAP = 24000`；正文 = SKILL.md 去掉开头 `---…---` frontmatter 后的 UTF-8 字节数。
- 超限追加 `find("skill/size-cap", "warning", f"{d.name}/SKILL.md", None, f"正文 {n} 字节 > {SKILL_BODY_BYTES_CAP}（agy 只加载前 24000 字节）", n, SKILL_BODY_BYTES_CAP, fix="把细节下沉到 references/")`。沿用 `skill/size-cap` 规则 id，不新增规则（新规则要登记进 references，正文本轮不动）。
- docstring 的 `skill/size-cap` 行补「正文 ≤ 24000 字节（warning）」。

- [ ] **Step 1: selftest 夹具加一个正文 24001 字节、行数合规的 skill，`want["skill/size-cap"]` 由 1 改为 2**；另加一个正文恰好 24000 字节的不报
- [ ] **Step 2: 跑确认失败**：`python3 skills/pipeline/scripts/health-lint.py --selftest`
- [ ] **Step 3: 实现**
- [ ] **Step 4: 跑确认通过**：`bash scripts/check-python.sh` → OK；`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills` 恰好报出 `dev-workflow`、`verify`、`pipeline`、`requirements`、`adversarial-review` 五条 size-cap warning
- [ ] **Step 5: Commit** `feat(health-lint): SKILL.md 正文超 24000 字节报警（agy 加载上限）`

### Task 4: agy 真实会话实测

⛔ 会改用户本机 agy 插件安装，执行前须用户同意；不同意则跳过并在交付时说明。

- [ ] **Step 1:** `bash adapters/agy/install.sh`，`agy plugin list` 确认 keel 已装
- [ ] **Step 2:** 临时 keel 项目里 `agy --dangerously-skip-permissions -p …`：① skill 列表里能看到 keel 的 skill，记下显示名（有无前缀）② `write_file` 改状态文件被拦 ③ `edit_file` 改代码后结果带 `devdocs-drift` ④ 会话开始写出 `.keel/bin/keel`
- [ ] **Step 3:** `agy plugin uninstall keel`，确认 `~/.gemini/config/plugins/` 恢复原状
- [ ] **Step 4:** 结果写进 `adapters/README.md` § 状态，AGENTS.md agy 行填调用形式；Commit `docs(adapters): 记录 agy 实测结果`
