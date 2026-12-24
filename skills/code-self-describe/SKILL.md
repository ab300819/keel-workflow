---
name: code-self-describe
description: 创建、更新或审计模块级 CLAUDE.md 与源文件 INPUT/OUTPUT/POS 描述，帮助导航代码。项目根记忆维护用 agent-memory。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion
---

# 代码自描述

在代码里放两层导航说明：模块目录的 `CLAUDE.md`，和源文件开头的 INPUT / OUTPUT / POS 注释。目录级 `CLAUDE.md` 只有会自动加载它的客户端（如 Claude Code）能直接受益，别的客户端要主动打开；项目只用后一类客户端时，生成前先告诉用户这一点。

接受中英文提问，中文回复；生成的说明与头部注释用中文。

| 层级 | 载体 | 内容 | 谁写 |
|------|------|------|---|
| 项目级 | 根 `CLAUDE.md` | 模块列表、全局约束 | agent-memory，本 skill ⛔ 不改；要改的写进报告 |
| 模块级 | 目录 `CLAUDE.md` | 地位、逻辑、约束、业务域清单，按[模板](templates/claude-md-template.md) | 本 skill |
| 文件级 | 源码头部注释 | INPUT（依赖谁）、OUTPUT（公开什么）、POS（在模块里的位置），按[多语言示例](templates/header-comment-examples.md) | keel 任务里随代码写，见[单卡流程](../shared/card-flow.md#步骤)；其余情况由本 skill |

描述只说这个模块做什么、依赖谁，离开 keel 也读得懂。为哪条需求写的由任务卡登记的提交追溯，⛔ 不进代码：不新增 `@requirement` / `@satisfies` / `@verifies` / `@testcase` 标注，存量留着不清理。

## 模式

用户说「生成自描述」→ 初始化（可带模块路径）；「更新描述」→ 更新（可带文件路径）；「检查描述新不新」→ 审计。没说清时：没有模块级 `CLAUDE.md` 用初始化，有且代码有未同步的变更用更新，否则审计。委托方在握手 task 写「初始化」「更新」或「审计」；写明「只更新这些模块的说明」时，只改列出的模块里已有的 `CLAUDE.md`，⛔ 不动源码文件，没有就直接返回。

| 模式 | 范围 | 写什么 | 确认 |
|------|---------|---|---------|
| 初始化 | 全项目或指定模块 | 新建模块说明、头部注释 | 逐模块 |
| 更新 | 变更的文件（没指定时看 `git diff`）与所在模块 | 现有的说明与变更文件的头部注释 | 自动生成区块与头部注释免确认，其余逐项确认 |
| 审计 | 全项目 | 不改任何文件，只报告 | 无 |

### 写入策略

握手 `workspace_context.capabilities.code_metadata_write_policy` 为 `explicit_opt_in`（shell 和 linked 都是）时默认跳过，输出 ℹ️ 说明原因、不报错：这两种布局就是不让私有产物进代码仓。只有用户明确要求写进代码仓才做，普通的「更新描述」或委托方的「更新」不算授权；动手前按 `workspace_context.code_roots` 逐个确认「这些文件会进入 <code_root>，若该仓将公开请确认可接受」。`unrestricted` 照常。⛔ 不读 `mode` 自行分支。契约见 [shared/constraints.md](../shared/constraints.md) §3。

## 写法

- 内容来自实际的导入、导出和代码，⛔ 不凭目录名猜；推断不出 POS 的标「待确认」。
- 头部注释放在文件开头、import 之前；shebang、编码声明、编译指令、许可证声明等必须在最前面的，仍排在它前面。
- 不处理隐藏目录、构建产物、依赖目录、空目录和配置目录；测试目录不生成 `CLAUDE.md`，测试文件仍写头部注释。
- 更新前先读现有描述，只改真正变了的；手写的内容 ⛔ 不动，与自动内容矛盾时保留手写的并提示。更新到哪一级按[更新规则](templates/update-rules.md)。

## 审计报告

直接回复，不写文件：两层各自的覆盖率（有描述的 / 应有的）；缺描述的模块与文件；过期或不准的描述，逐条写明哪里对不上（如「`user.service.ts` 新增了 `deleteUser`，业务域清单没有」）。
