# adapters

⚠️ **只在插件安装路径下生效。**

**结构（2026-12-17）：主体一份，适配各端一个目录。** 判定与检查全在主体 `skills/shared/scripts/`（`keel.py event`
与 `checks/`），`adapters/<client>/` 只把该端的事件形状翻成 `keel.py event pre|post|session-start`，再把
`{"action","message"}` 翻回该端的拦截 / 提示方式。adapter 之间不互相引用，不设 `adapters/shared/`；边界由
`bash scripts/check-adapters.sh` 检查。设计与取舍见[设计稿](../docs/superpowers/specs/2026-12-17-client-adapters-design.md)。

**门进工具，hook 是其中一层（2026-11-19）。** 状态类规则由 `keel.py` 校验、adapter 拦截，skill 正文只写原因与用法；
`devdocs-drift` / `skill-flag-lint` / `devdocs-layout` 只做提示。见[门禁机制化设计稿](../docs/superpowers/specs/2026-11-19-keel-mechanized-gates-design.md)。

## 调用前提（接口契约）

- pre / post：项目根存在 `docs/devdocs/` 或 `skills/pipeline/scripts/health-lint.py` 之一时，adapter 才调用主体；否则放行且不输出。
- session-start：一律调用，说不说由主体按项目情况定。skill 支持 `keel:` 前缀的客户端带 `--skill-prefix keel:`，提示里的 skill 名才对得上。

缺 python3、主体出错或超时（30 秒）、主体输出不是合法 JSON 时同样静默放行。

## 各端入口

| 端 | 分发入口 | adapter | 事件 |
|---|---|---|---|
| Claude Code | `.claude-plugin/plugin.json` 的 `hooks` → `adapters/claude/hooks.json` | `adapters/claude/hook.py` | SessionStart；Pre/PostToolUse，matcher `Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` |
| Codex CLI | 根 `plugin.json` 的 `extensions.com.openai.hooks` → `adapters/codex/hooks.json` | `adapters/codex/hook.py` | SessionStart；Pre/PostToolUse，matcher `apply_patch\|Bash`（`apply_patch` 一个补丁多文件逐个送检） |
| OpenCode（仅 v2） | 根 `package.json` 的 `main` → `adapters/opencode/plugin.js` | 同左（并用 `ctx.skill.transform` 注册 `skills/`） | `setup`；`session.hook("context")`；`tool.hook("execute.before"/"execute.after")`，工具 `edit\|write\|patch\|shell` |
| Pi | 根 `package.json` 的 `pi` 字段（`skills` 交 Pi 发现，`extensions` → `adapters/pi/extension.ts`） | 同左 | `session_start`；`tool_call` / `tool_result`，工具 `edit\|write\|bash` |
| agy | `bash adapters/agy/install.sh`（暂存真实文件后 `agy plugin install`） | `adapters/agy/hook.py`，插件目录 `hooks.json` | SessionStart；Pre/PostToolUse，matcher `write_file\|edit_file\|run_command` |

安装：OpenCode `opencode plugin add github:ab300819/keel-workflow`；Pi `pi install git:github.com/ab300819/keel-workflow`；agy 克隆仓库后 `bash adapters/agy/install.sh`，更新拉代码后重跑。

主体输出的落实方式：

| 端 | block | message |
|---|---|---|
| Claude Code / Codex | Pre `permissionDecision: deny`；Post `decision: block` | `additionalContext` |
| OpenCode | `execute.before` 里 throw | 追加进 `result.content`（字符串或数组，保持原形状；该端无 additionalContext 通道）；session-start 用 `session.hook("context")` 追加一段 system 文本，每个会话只算一次 |
| Pi | `tool_call` 返回 `{ block: true, reason }` | 追加进 `tool_result` 的 `content`；session-start 用 `pi.sendMessage(…, { deliverAs: "nextTurn" })` |
| agy | Pre `decision: deny` | Post 追加进 `overwriteResult`；session-start 用 `injectSteps` |

skill 调用形式：Claude Code / Codex 可用 `/keel:<name>`；OpenCode 由 `plugin.js` 注册为 `keel:<name>`（2026-12-17 实测：按裸名要求加载 `agent-memory` 时模型调用的是 `keel:agent-memory`，正文裸名委托仍可解析）；Pi 不支持冒号命名，用 `/skill:<name>`。

## 检查项

| 检查 | 作用域 | 触发 | 干什么 |
|---|---|---|---|
| 门禁（`keel.py event pre`） | 用户 keel 项目 | Pre，编辑与 shell | 拒绝直接编辑 `state/`、`records/`、`.keel/`（K1/K2），按字面拒绝人工专属命令（`state accept`、降门档位） |
| 门禁（`keel.py event post`） | 用户 keel 项目 | Post，编辑与 shell | 核对状态完整性与体积棘轮；违规时拦回（每次工具调用都重报，直到改回） |
| 接手与询问 | 全部 git 项目 | session-start | keel 项目：提示由 keel 接手，附当前阶段。普通项目：没记过选择时请模型问一次要不要用 keel，答案由 `keel use yes\|no` 记进 `~/.config/keel/projects.json`；选了不用就不再提示 |
| 垫片 | 用户 keel 项目 | session-start | 写 `.keel/bin/keel`（指向当前插件版本的 `keel.py`） |
| 仓库检查 | 用户 keel 项目 | session-start | 缺 git 钩子时提示补装；主分支上有需求级文件时报告来源分支与提交；项目级记录有问题时列出 |
| 台账进度 | 用户 keel 项目 | session-start | 现算进行中 / 可开工 / 批量断点，一行；台账不完整时不报 |
| 旧版文件提示 | 用户 keel 项目 | session-start | 旧版上下文与状态文件仍在时提示一行建议删除，不删文件 |
| `checks/devdocs-drift` | 用户 keel 项目 | Post，编辑与 shell | 改了代码但 `docs/devdocs/` 没动 → 一行提示。5 分钟冷却 |
| `checks/skill-flag-lint` | skill 库自身 | Post，仅编辑，且改的是 `skills/**/*.md` | 跑 `health-lint.py --skills-dir`（`flag/dangling-reference` + 4 条 `skill/*`）。2 分钟冷却 |
| `checks/devdocs-layout` | 用户 keel 项目 | session-start | 跑 `health-lint.py --target` 取 `layout/*` → 一行提示。无冷却 |

- `devdocs-drift` 看 `git status`，与用哪个工具改的无关，所以必须覆盖 shell；`skill-flag-lint` 依赖编辑路径，shell 调用不跑。
- `devdocs-layout` 跑真实扫描而非启发式探针（实测 0.11s / 22 文件、0.48s / 360 文件），提示与手动全量扫描一致。它也承担原 pipeline 路由时的健康探针。它只扩大触达，不能证明用户会处理。
- `skill-flag-lint` 受 `health-lint.py` 限制：`REL_LINK_RE` 只认 `./` / `../` 开头的链接，裸相对链接（`references/x.md`）不在检查范围。别把「没报」当成「没断链」。

回归：`bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh`、`bash adapters/claude/test.sh`、`bash adapters/codex/test.sh`、`bash adapters/agy/test.sh`、`node adapters/opencode/test.mjs`、`node adapters/pi/test.mjs`；主体单测在 `bash scripts/check-python.sh`。

## 已知漏口

> 本节是已知漏口的唯一清单；[README.md](../README.md) 与 [docs/architecture.md](../docs/architecture.md) 只链接此处。
> 门禁三端差异与依据见门禁机制化设计稿 §6。

1. 本地 `.keel/manifest.json` 可被 shell 伪造（Pre 拒绝编辑工具写 `.keel/`，shell 写不拦）。pre-commit 读的是同一份 manifest，挡不住伪造；兜底只有提交时审阅 `state/`、`records/` 的 diff。
2. K8（需求级文件不进主分支）只由本地 git 钩子拦：代码托管平台上的合并、cherry-pick、显式带 `--ff` 的合并不经过钩子，会话启动时才报告。
3. 人工专属步骤（`state accept`、降门档位）：`/dev/tty` 只是威慑（pty 可伪造）；Pre-shell 按字面拦截普通调用，`sh -c`、变量、`eval`、脚本等变形调用拦不住。
4. Codex：hook 出错或超时放行；改动 hook 脚本或路径的插件更新后须在 `/hooks` 重新信任；重新信任之前会话启动不跑，垫片仍指向旧版，旧版目录删了之后 git 钩子也只警告不检查。工具名 `apply_patch`、`Bash` 按[官方文档](https://learn.chatgpt.com/docs/hooks)，SessionStart 与这两个工具都未在登录后的真实客户端里触发过。
5. OpenCode：`execute.before` 里 throw 拒绝（2026-12-17 opencode 2.5.0 实测生效）；没有 `session.hook("context")` 的旧版本收不到会话开始提示，只写垫片。
6. OpenCode / Pi：Pre 只落实 block，allow 附带的提示丢弃。
7. 不支持原生 Windows（依赖 bash 与 fcntl）；WSL / Git Bash 未测。
8. Post 对未修复的违规每次工具调用都重新拦回（有意）；`keel gate report` 的头部数字按去重后的发现数计。
9. pre-commit 可跳过：`git commit --no-verify` 或删掉 hook 即不检查；垫片自检失败（退出码 4：缺 python3 或插件里的 `keel.py`；或 126/127）时只警告、不检查。keel 已运行但完成不了检查（退出码 3，如状态读不出、manifest 损坏）时拒绝提交。
10. 替换状态文件与更新 manifest 之间若崩溃或被杀，manifest 仍是旧值，之后工具自己写入的内容会被判为 K1 并拦下所有写命令。恢复：人另开终端执行 `.keel/bin/keel state accept`。
11. manifest 登记过、HEAD 与工作区都没有的状态文件按「切分支带走」处理，不算违规：与第 1 条同类，模型用 shell 删掉一个未提交的工具写入即可不被发现（已提交的被删照常拦）。
12. 合并、cherry-pick、rebase 进行中时，`MERGE_HEAD` / `CHERRY_PICK_HEAD` / `REBASE_HEAD` 指向的提交里的版本算合法。与第 1 条同类可伪造：模型可以自己写 `.git/MERGE_HEAD` 指向一个含伪造状态的提交。兜底同样只有提交时审阅 `state/`、`records/` 的 diff。
13. 另一个会话持写锁超过 1 秒时，Post 跳过本次 K1/K2 并在输出里说明（K4 照常）；`keel check` 与 pre-commit 则以退出码 3 失败，不放行。
14. 超时叠加：主体对每项检查各限 10 秒且串行，adapter 对整次主体调用限 30 秒；最坏情况（多项检查都慢）整次被杀，门禁结果丢失并放行。
15. agy：运行时不跟随软链，所以由 `install.sh` 拷成真实文件再安装，更新须重跑；SKILL.md 正文只加载前 24000 字节（超出部分模型看不到）；Post 没有拦截通道，只能追加提示。

## 写 adapter 的坑（实测踩过）

- ⛔ **不要用 `timeout(1)`**：macOS 默认没有。`timeout 1 cat || true` 会静默吞掉整个 stdin payload，hook 永远不触发且没有任何错误。
- PostToolUse **每次工具调用都触发**，提示类检查不加冷却必然变噪声。
- ⛔ **matcher 别只写编辑类工具**：用 shell 改文件不属于它们，门禁与 drift 全程不触发。

## ⛔ 改完当场测不到（2026-09-16 实测）

adapter 与 `skills/` **只从插件安装路径加载**，工作树的改动不即时生效。链路三级都会卡：

```text
工作树 HEAD
   │  ① 未推送的 commit 进不了下一级
   ▼
marketplaces/<mp>/          ← git clone，`/plugin` 会 pull 到最新
   │  ② ⛔ 安装目录按版本号建：cache/<mp>/<plugin>/<version>/
   │     version 没变 → 更新器认为「已是最新」→ 一个文件都不拷
   ▼
cache/<mp>/<plugin>/<ver>/  ← 实际被加载的那份（Skill 工具报的 base directory）
   │  ③ 会话读入一次后缓存；`/reload-plugins` 可原地刷新，不必重开会话
   ▼
本会话的 skill 正文 / hooks.json
```

**② 是主卡点，实测**（2026-09-17）：推送 `7fa9a98` 后跑 `/plugin update` + `/reload-plugins`，marketplace clone 确实 pull 到了 `7fa9a98`（`hooks.json` mtime 更新），但 `cache/…/2.0.0/hooks/hooks.json` 的 mtime 纹丝不动，`installed_plugins.json` 里记的仍是旧 commit —— 因为 `plugin.json` 的 `version` 一直是 `2.0.0`。

> 版本号规则见 [AGENTS.md](../AGENTS.md)「架构与分发」。完整生效路径：bump version → commit → push → `/plugin update` → `/reload-plugins`（或新会话）。

**③ 不是死路（2026-09-17 实测）**：手工把新文件拷进 `cache/…/` 后，同一会话里跑 `/reload-plugins`，新起的子代理立刻拿到新正文。所以「改完当场测不到」的责任全在 ②，不在会话生命周期。

同理，下面记的「已验证」一律指**被安装的那一版**，不是工作树。

## 状态

> 2026-12-17 之前的记录是旧 `hooks/` 共用适配层（`hooks/hooks.json`、`hooks/keel-gate`、`hooks/devdocs-*`、`hooks/opencode-plugin.js`）的验证，作为历史保留；3.4.0 的 `adapters/` 尚未在真实客户端验证，以下表新增行为准。背景见
[docs/audits/2026-08-28-skill-soft-trigger-miss-brief.md](../docs/audits/2026-08-28-skill-soft-trigger-miss-brief.md)。

| 验证项 | 状态 |
|---|---|
| 3.4.0 `adapters/` 各端回归脚本（真实形状 payload） | ✅ 2026-12-17 全过 |
| 3.4.0 OpenCode 真实会话触发 | ✅ 2026-12-17，opencode 2.5.0 `opencode run --standalone`，`git+file://` 本地包：`write` 改状态文件被 K1 拦下（throw 文案送达模型）；`edit` 改代码后结果末尾追加 `devdocs-drift` 提示；setup 写出 `.keel/bin/keel`；skill 以 `keel:<name>` 注册。注意：`plugins` 里写本地绝对路径不会加载，须用 `git+file://…#<分支>` |
| 3.4.0 Pi 真实会话触发 | ✅ 2026-12-17，pi 1.7.0 `pi -p`，`pi install <本地路径>`：skill 以裸名加载（`pipeline`、`agent-memory`）；`write` 改状态文件被 K1 拦下（reason 送达模型）；`edit` 改代码后结果末尾追加 `devdocs-drift` 提示；`session_start` 写出 `.keel/bin/keel`。`/skill:<name>` 交互调用与 `nextTurn` 消息未验证 |
| 3.4.0 agy 真实会话触发 | ✅ 2026-12-17，agy 1.5.32 `agy -p`，`bash adapters/agy/install.sh` 安装：skill 以裸名可见（`pipeline`、`agent-memory`）；`write_file` 改状态文件被 K1 拦下（deny reason 送达模型）；`edit_file` 改代码后结果末尾追加 `devdocs-drift` 提示；SessionStart 写出 `.keel/bin/keel`。交互式 slash 调用未验证 |
| 3.4.0 Claude Code / Codex 真实会话触发 | ⬜ 未跑（需用户在新会话 / `/hooks` 重新信任后验证） |
| （历史）脚本逻辑（构造 payload，9 个场景：该响 / 文档跟上 / 只改文档 / 冷却 / 非 keel 项目 / 非 skills 路径 / lint 干净 / lint 有 finding / Bash 形状 payload） | ✅ 2026-09-16 全过 |
| （历史）Claude Code 真实会话触发 | ✅ 2026-09-16，`Edit` 埋断链探针，`additionalContext` 正确送达 |
| （历史）Codex CLI 真实会话触发 | ⬜ 未跑 |
| （历史）`devdocs-layout` 脚本逻辑（非 keel 项目须静默 / 合规项目须静默 / 有待处理项的项目须命中 8 项） | ✅ 2026-09-24 全过 |
| （历史）`devdocs-layout` 真实会话触发（SessionStart） | ✅ 2026-09-28，两个 keel 项目的 `resume` 会话，见下方记录；`startup` / `compact` 未在 keel 项目中实际观察到 |
| （历史）OpenCode v2 真实会话触发 | ✅ 2026-09-30，opencode 2.0.20 `opencode run`：`git+file://` 包安装后 `patch` 与 `shell` 均触发 `devdocs-drift`，模型原文复述提示；插件注册的 skill 可被 skill 工具加载；`skill-flag-lint` 仅验证了 patch 路径提取 |
| （历史）`Bash` matcher 真实会话触发 | ✅ 2026-09-17，装上 2.0.1 后一次 `Bash` 调用触发 `devdocs-drift`，提示正确指名该文件 |

### （历史）`devdocs-layout` 的 SessionStart 真实触发

**验证记录**（2026-09-28，plugin 2.1.0，Claude Code 2.1.28）：从会话 jsonl 取证，两个 keel 项目各有一次
`SessionStart:resume` 调起该 hook，退出码 0，耗时 83 / 143 ms；紧随其后出现 `hook_additional_context` 条目，
说明提示已送进模型上下文。`SessionStart` 未设 matcher，`startup` / `compact` / `clear` 走同一注册。

`/reload-plugins` 验不了 SessionStart：它重载定义，不重新放 `SessionStart` 事件；本仓自身没有 `docs/devdocs/`，
layout 检查在这里必然静默。要验须在**有待处理项的 keel 项目**里**新开一个会话**；不出现提示时先分清是哪一环
（事件没被调起 / 调起了但检查静默 / 输出了但没送达），再动代码。
