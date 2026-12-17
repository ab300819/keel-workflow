# 客户端适配层拆分：主体统一、adapters/ 各端独立

- 日期：2026-12-17
- 分支：`design/client-ports`
- 推翻的决策：AGENTS.md「三端共用同一份 skills/，不建 dist/」中关于**适配层共用**的部分（`skills/` 仍共用、仍不建 dist/）

## 1. 为什么

用户原话：「随着 agent 适配层越来越多，需要开几个适配的 port，主体统一维护，适配层独立管理，避免前行兼容」。追问后澄清：「强行兼容是指期望用一套适配层兼容各 agent，导致适配层耦合严重，各适配 port 应当使用各家的 sdk 或扩展，做专业适配，主体内容一致」。

现状里这种耦合的具体表现：

- 检查脚本 `hooks/devdocs-drift`、`hooks/devdocs-layout`、`hooks/skill-flag-lint` 读 Claude Code 的输入形状（`tool_input.file_path`）、打印 Claude Code 的输出形状（`hookSpecificOutput.additionalContext`），用 Claude Code 的环境变量（`CLAUDE_PROJECT_DIR`、`CLAUDE_PLUGIN_ROOT`）。
- `hooks/opencode-plugin.js` 先把 OpenCode 事件伪装成 Claude Code payload 喂给这些脚本，再从 Claude Code JSON 里抠出人话（`extractContext`、`filePathOf`）。
- `skills/shared/scripts/keellib/hookio.py` 一个模块解析三端输入形状，`client()` 靠工具名猜客户端（`apply_patch`/`shell` → codex，其余 → claude）。
- Claude Code 与 Codex 共用一份 `hooks/hooks.json`，matcher 里混着两端的工具名。

每加一端，这几处都要再塞一种形状。目标客户端还有 Pi 和 agy。

## 2. 目标 / 非目标 / 反目标

**目标**

1. 主体（`skills/` 全部，含 `skills/shared/scripts/` 里的 keel 工具与检查逻辑）不认识任何客户端：没有客户端名分支、没有客户端输入/输出形状、没有客户端环境变量。
2. 每个客户端一个 `adapters/<client>/`，用该端官方机制（hooks 契约 / 插件 API / 扩展 API）做适配，只依赖主体对外的一个中立接口。
3. 本轮落地：Claude Code、Codex、OpenCode v2 三端拆到 adapters/，再新增 Pi adapter，验证「加一端 = 加一个 adapters/ 目录 + 根入口一行，主体零改动」。
4. 安装地址与安装命令全部不变，用户可见行为（拦什么、提示什么）不变。

**非目标**

- agy：原定下一轮，2026-12-17 用户要求在本分支继续，设计见 §6。
- skills 正文里写死的 Claude Code 工具名（58 个文件含 `AskUserQuestion`/`TodoWrite` 等）：违反现有「共享规格使用工具无关表述」规则，由并行会话清理；adapter 不负责改写正文。
- 构建步骤、dist/、多仓。
- 改 skill 名、改 `devdocs` 命名。

**反目标**（技术上能跑也算失败）

- 主体里出现 `if client == …` 或任何客户端专属分支。
- 出现 `adapters/shared/` 或类似的「各端公共归一化层」——那就是被拆掉的强行兼容层换了个地方。adapter 之间的少量重复（如 Claude Code 与 Codex 的 hook 脚本相似）是接受的代价。
- adapter 之间互相 import / 引用。

## 3. 方案取舍（用户已选 A）

| 方案 | 取舍 |
| --- | --- |
| **A. 仓内 `adapters/<client>/`，根目录只留各端规定必须在根的入口文件，无构建**（选定） | 安装地址全不变；改完即发；根目录仍有入口文件（各端硬性要求） |
| B. 每个 adapter 构建成独立发布产物 | 主体目录最干净；多构建步骤、忘构建即发旧版、安装地址变、版本号多处同步 |
| C. 主体一仓 + 每端一仓 | 边界最硬；改一次主体要在多仓升级，跨仓测试难 |

B/C 换来的隔离，A 用目录边界 + 一个边界检查脚本（§5.4）就能拿到；B/C 多出的构建、同步、重装成本当前没有对应收益。

目录名用 `adapters/` 而非 `ports/`：按端口-适配器模式，主体给出的中立接口是 port，各端实现是 adapter（用户确认）。

## 4. 已查清的各端约束

| 端 | 安装 | 根入口（不可挪） | 适配机制 |
| --- | --- | --- | --- |
| Claude Code | marketplace，`source: "./"` | `.claude-plugin/{plugin,marketplace}.json` | command hooks，stdin JSON / stdout JSON；`plugin.json` 可用 `hooks` 字段指向非默认路径 |
| Codex | marketplace，`.agents/plugins/marketplace.json` | 根 `plugin.json`（`extensions.com.openai.hooks` 指 hooks 文件） | command hooks，与 Claude Code 同形但工具名不同（`apply_patch`、`shell`），原生变量 `PLUGIN_ROOT`（`CLAUDE_PLUGIN_ROOT` 只是 legacy 别名） |
| OpenCode v2 | `opencode plugin add github:…`，装仓库根包 | 根 `package.json` 的 `main` | 插件 API：`ctx.skill.transform` 注册 skill，`ctx.tool.hook("execute.before"/"execute.after")`；无 additionalContext 通道，只能追加进工具结果 |
| Pi 1.7.0 | `pi install git:github.com/…`，装仓库根包 | 根 `package.json` 的 `"pi": {"skills": [...], "extensions": [...]}`（与 OpenCode 的 `main` 同文件共存，互不干扰） | TS 扩展：`pi.on("tool_call")` 返回 `{block, reason}` 可拦；`pi.on("tool_result")` 可改结果；`session_start` / `before_agent_start` 可注入。skill 名只能小写字母数字连字符，无命名空间，调用 `/skill:<name>` |
| agy 1.5.32（下一轮） | 插件市场或手动放进 `~/.gemini/config/plugins/<dir>/`，**不从 git 装** | 无仓库根要求 | 插件目录自含 `plugin.json`、`skills/`、`hooks.json`、`rules/AGENTS.md` |

文档位置：Pi `~/.pi/agent/install/releases/1.7.0/node_modules/@earendil-works/pi-coding-agent/docs/{skills,packages,extensions}.md`；agy `~/.gemini/antigravity-cli/builtin/skills/plugin/SKILL.md`；Claude Code / Codex / OpenCode 契约依据见现 `hooks/README.md`。

## 5. 设计

### 5.1 目录

```text
skills/                          主体（不变；新增 shared/scripts/checks/）
  shared/scripts/
    keel.py                      新增中立命令 `event`（§5.2）
    keellib/hookio.py            删去三端形状解析与 client()，只留判定
    checks/                      由 hooks/ 迁入的检查逻辑，去掉客户端契约
adapters/
  README.md                      总览：各端入口表、已知漏口、分发链路说明（由 hooks/README.md 迁入）
  claude/  hooks.json + hook 脚本
  codex/   hooks.json + hook 脚本
  opencode/plugin.js
  pi/extension.ts
.claude-plugin/plugin.json       加 "hooks": "./adapters/claude/hooks.json"
plugin.json                      extensions.com.openai.hooks → ./adapters/codex/hooks.json
package.json                     main → ./adapters/opencode/plugin.js；加 "pi" 字段
hooks/                           删除
```

### 5.2 主体中立接口（port）

一个命令，每个事件 adapter 只调一次：

```text
keel.py --root <项目根> event <pre|post|session-start> [--client <标签>]
        [--kind edit|shell] [--path <相对或绝对路径> ...] [--command <shell 命令文本>]
```

- `--client` 只是写进门禁日志的标签，主体不据此分支。
- `pre`：门禁 K1/K2 判定（按路径）+ 拦「模型代人执行」的 keel 命令（按 `--command`）。
- `post`：门禁 Post 判定 + devdocs-drift + skill-flag-lint（后者只在 skill 库自身仓库里生效，判据不变）。
- `session-start`：写项目垫片（现 `install-shim`）+ devdocs-layout 提示。
- 输出 keel 自己的格式，一行 JSON，无话可说时不输出：

```json
{"action": "allow" | "block", "message": "给模型看的文字"}
```

- **调用前提**（接口契约的一部分，供 adapter 廉价预筛，免得每次工具调用都起 python3）：项目根存在 `docs/devdocs/` 或 `skills/pipeline/scripts/health-lint.py` 之一才调用，否则 adapter 直接放行。这两个标记只写在本接口说明里一处，adapter 照抄这条契约，不自行判断「是不是 keel 项目」；更细的判据（drift/layout 认 `00-baseline.md`/`01-requirements.md` 等）仍在主体里。〔我的决定：在「主体全权判断但每次多一个 python3 进程」与「adapter 各自预筛」之间取中〕
- 缺 python3、内部出错：一律静默放行（与现状相同的兜底语义）。
- 各检查的现有行为保持：drift 5 分钟冷却、flag-lint 2 分钟冷却、layout 无冷却，提示文案不变。
- **有意的行为变化**：每个事件只调一次 `event`，触发面不再按检查各配 matcher。结果是 Codex 的 `apply_patch` / `shell` 与 `MultiEdit` 改文件后也会触发 devdocs-drift（现在漏触发）。视为顺带修复，不为保持旧触发面给接口加「选检查」参数。〔我的决定〕

### 5.3 各 adapter 的职责

每个 adapter 只做三件事：读本端事件 → 映射成一次 `event` 调用 → 把结果按本端方式交出去。

| adapter | 取路径 / 命令 | `block` 怎么交 | `message` 怎么交 |
| --- | --- | --- | --- |
| claude | `tool_input.file_path` 等；项目根 `CLAUDE_PROJECT_DIR` | pre：`permissionDecision: deny`；post：`{"decision":"block"}` | `hookSpecificOutput.additionalContext` |
| codex | `apply_patch` 补丁头解析路径；项目根取 payload `cwd`；插件根 `PLUGIN_ROOT` | 同 Codex hooks 契约 | 同 Codex hooks 契约 |
| opencode | `event.input` 的 filePath / `patchText` 补丁头 | pre：`throw new Error(message)`；post：无拦截通道，追加进结果 | 追加进 `event.result.content` |
| pi | `tool_call` 的 `event.input`（edit/write 的 path，bash 的 command） | `tool_call` 返回 `{block: true, reason}` | `tool_result` 追加 content；session-start 用 Pi 的注入事件 |

补丁头解析（`*** Add/Update/Delete File:`、`*** Move to:`）从 `hookio.py` 移到需要它的 adapter 里（codex、opencode 各一份）。`keel.py hook paths` 子命令随之删除。

OpenCode / Pi adapter 照现在的做法注册 skill：OpenCode 用 `ctx.skill.transform` 读 `skills/*/SKILL.md`；Pi 走 `package.json` 的 `pi.skills: ["./skills"]`（`skills/shared/` 无 SKILL.md，不会被当成 skill）。

### 5.4 边界检查（工具保证，不靠规格文字）

新增 `scripts/check-adapters.sh`，纳入验证流程：

1. `skills/*/scripts/`（主体代码，含 `shared/scripts/` 与 `pipeline/scripts/health-lint.py`；测试与 fixture 除外）不得出现 `adapters/` 路径、客户端名字面量（claude / codex / opencode / pi / agy，大小写不敏感）、`CLAUDE_*` / `PLUGIN_ROOT` 环境变量。豁免：`.claude/rules/` 开头的路径——那是 devdocs 协议规定的用户项目文件位置（如 `.claude/rules/devdocs-state.md`），改它属于协议改动，不在本轮。〔我的决定〕
2. `adapters/<x>/` 不得引用 `adapters/<y>/`。
3. 不存在 `adapters/shared/` 或 `adapters/` 下除各端目录与 `README.md` 外的东西。

skills 正文（SKILL.md / references）不在检查 1 的范围内——那是并行会话在清的另一件事。

### 5.5 OpenCode 的 `keel:` 前缀（并入本轮）

OpenCode 的 skill 名是 `ctx.skill.transform` 里填的自由字符串，现在填裸名所以无前缀。改成 `keel:<name>` 只动 opencode adapter 一行，但必须先实测：正文里的裸名委托（如 `Task: /agent-memory`）在改名后是否仍能解析。实测能解析才改；不能则保持裸名，并在 `adapters/README.md` 记录原因。

实测前提：用户本机 `~/.config/opencode/skills/` 有 33 个指向本仓 `skills/` 的旧软链（2026-09-16），文件系统 skill 优先于插件注册的，会遮住插件版本。实测需在不受这些软链影响的环境里做；是否处理这些软链由用户决定，本设计不动用户本机配置。

Pi 不支持冒号命名，保持裸名，调用形式 `/skill:<name>`。

### 5.6 文档与规则同步

- AGENTS.md「架构与分发」：表格改为指向 `adapters/`；把「三端共用同一份 skills/，不建 dist/」改为「各端共用同一份 skills/（主体），适配各在 `adapters/<client>/`，不建 dist/」，并加 Pi 行；「验证与交付」里 `hooks/` 测试命令改到新位置，加 `check-adapters.sh`。
- `docs/architecture.md`：四层防线里 `hooks/keel-gate` 的引用改到 adapters；记录本决策并链接本设计稿。
- `README.md`：`hooks/README.md` 链接改为 `adapters/README.md`；安装段加 Pi（`pi install git:github.com/ab300819/keel-workflow`）。
- 历史设计稿、计划、审计记录里的 `hooks/` 路径不改（是记录）。
- 版本：两份 `version` 升到 3.4.0（新增 Pi 支持，minor）。

## 6. agy adapter（2026-12-17 追加，用户选方案 A）

### 6.1 实测事实（agy 1.5.32，临时项目 `.agents/` 下验证，未动全局配置）

- 改文件 / 执行命令的工具与参数：`write_file`（`Path`、`Content`）、`edit_file`（`Path`、`Target`、`Replacement`）、`run_command`（`CommandLine`）。payload 是 camelCase，项目根取 `cwd`。
- PreToolUse 输出 `{"decision":"deny","reason":…}` 即拦截，reason 送达模型。
- PostToolUse 输入带原始结果 `result`（字符串，文档未写）；输出 `{"overwriteResult": result + 提示}` 即可把提示追加在原结果后，模型读得到。无 Post 拦截通道。
- SessionStart 输出 `{"injectSteps":[{"systemMessage":{"systemMessage":…}}]}`，模型收到。
- hook 经 `sh -c` 执行，工作目录 = 插件目录，环境变量 `PLUGIN_ROOT` = 插件目录；hook 非 0 退出 / 超时 / 输出非法时一律放行。
- **运行时不跟随软链**：插件里的 `skills` 软链（整体或逐个）都不加载，真实目录才加载；`agy plugin validate` 却跟随，不能拿它证明可用。`agy plugin install` 遇到指向插件外的软链直接拒装。
- **SKILL.md 正文只加载前 24000 字节**：`dev-workflow`、`verify`、`pipeline`、`requirements`、`adversarial-review` 超出，在 agy 上尾部被截。属 skills 正文问题，不在本 adapter 范围，记入已知漏口并告知用户。

### 6.2 方案取舍

| 方案 | 取舍 |
| --- | --- |
| **A. 安装脚本把插件文件与 `skills/` 复制进临时目录，再 `agy plugin install`**（选定） | 走 agy 自己的安装登记，启用 / 停用 / 卸载用 agy 命令；仓库无副本；更新须重跑脚本 |
| B. 安装脚本直接复制到 `~/.gemini/config/plugins/keel` | 实现最简；绕开 agy 登记，卸载只能手删 |
| C. 仓库提交一份 skills 副本 | 违反单一真源，排除 |
| 用 `agy plugin install` 导入仓库的 Claude Code 插件格式 | 会把 Claude Code 的 hooks 原样套到 agy，正是本次要拆掉的强行兼容，排除 |

### 6.3 设计

```text
adapters/agy/
  plugin.json      {"name": "keel", 描述/作者等}，不写 version
  hooks.json       一个具名 hook "keel"：SessionStart / PreToolUse / PostToolUse
  hook.py          读 agy payload → 一次 keel.py event → 按 agy 契约输出
  install.sh       暂存 → 注入 version → agy plugin validate → agy plugin install
  test.sh
```

- 安装后的插件目录是 `<插件根>/{plugin.json,hooks.json,hook.py,skills/}`；`hook.py` 找 `$PLUGIN_ROOT/skills/shared/scripts/keel.py`（缺省按自身位置推出）。主体按 keel.py 位置推出的插件根正好是这个目录，垫片指向正确，主体零改动。
- `hooks.json`：PreToolUse / PostToolUse matcher `write_file|edit_file|run_command`；命令用相对路径 `python3 ./hook.py <事件>`（agy 不替换命令里的变量，工作目录就是插件目录）。
- `hook.py` 映射：edit 类取 `args.Path`，`run_command` 取 `args.CommandLine`；调用前提预筛同 §5.2；pre block → `{"decision":"deny","reason":msg}`，pre allow 附带的提示丢弃（同 OpenCode / Pi）；post 有 message（含 block）→ `{"overwriteResult": result + "\n\n" + msg}`；session-start 有 message → `injectSteps` 系统消息；其余输出 `{}`；任何错误输出 `{}` 并退出 0。
- `install.sh`：版本号从 `.claude-plugin/plugin.json` 读出写进暂存的 `plugin.json`（AGENTS.md 规定 version 只在两份 manifest 里，不新增第三份）；暂存目录复制 `skills/` 时解引用、排除 `tests/`；先 `agy plugin validate --strict` 以外的普通校验，再 `agy plugin install`；已装旧版时先卸载再装（具体以 agy 实测行为为准）。
- `scripts/check-adapters.sh` 规则 3 允许的目录加上 `agy`。
- 文档：AGENTS.md 分发表加 agy 行（安装 = 克隆仓库后跑 `adapters/agy/install.sh`，更新 = 拉代码后重跑；调用形式以实测为准）；`adapters/README.md` 入口表、已知漏口（软链、24000 字节截断、Post 无拦截通道）；README 安装段。

### 6.4 验证

- `adapters/agy/test.sh`：用 6.1 实测到的真实 payload 形状，覆盖 pre 拦状态文件、pre 拦「只能由人执行」的命令、post 追加 drift 提示且保留原 result、session-start 注入、非 keel 项目输出 `{}`、主体崩溃输出 `{}`。
- `install.sh` 在 `HOME=<临时目录>` 下跑通：生成的插件目录含真实 `skills/`、`plugin.json` 带正确 version、`agy plugin validate` 通过。
- 真实会话：经用户同意后装进本机 agy，临时 keel 项目里验证拦截 / 追加提示 / 会话注入 / skill 可见，测完 `agy plugin uninstall`。

## 7. 验证

- 主体：`bash scripts/check-python.sh`；`event` 命令的单测覆盖 pre/post/session-start 三种事件与静默兜底（替换 `test_hookio.py` 里三端形状的用例）。
- adapter：每端一组用真实形状 payload 的回归脚本（由 `hooks/test-keel-gate.sh`、`hooks/test-devdocs-drift.sh` 拆分而来），断言输出符合该端契约；`node --check` / Pi 扩展的类型或语法检查。
- 边界：`bash scripts/check-adapters.sh` 通过。
- 分发：逐端核对入口文件指向的路径存在、资源路径正确。
- 真实会话：能在本机实测的（OpenCode、Pi、Claude Code 经 `/reload-plugins`）实测；Codex 改 hooks 路径后须在 `/hooks` 重新信任；实测不了的在交付时明说。

## 8. 留给实现者

- 检查逻辑迁入 `checks/` 后用 bash 还是改写成 Python：实现者定，只要主体对外只有 `event` 一个入口、输出格式如 §5.2。
- claude / codex adapter 用 bash 薄壳还是 Python 脚本：实现者定；缺 python3 时须静默放行。
- Pi 扩展里 session-start 用 `session_start` + 发消息还是 `before_agent_start` 注入：实现者按 Pi 文档选能让模型读到的那个。
- 测试文件的具体拆法与命名。
