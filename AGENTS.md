<!-- 由 /agent-memory 生成，请通过该命令更新 -->

# keel

keel 是以插件形式分发的通用开发 harness，为 AI 辅助开发提供任务编排、执行约束、检查与验证能力，服务 Claude Code / Codex CLI / OpenCode / Pi / agy。skill 是能力载体，文档驱动开发是其中一套工作流；本仓维护整个插件，包括 skills、共享协议、模板、检查脚本、hooks 和客户端适配与分发配置。安装方式与能力索引见 [README.md](README.md)。与本仓零依赖的独立 skill 在 `skills-local` 仓，不在此维护。

## 工作流路由

本仓维护 harness 插件本身，不因修改插件而自动启动其文档驱动开发全流程。以下维护规则覆盖外部通用流程 skill 的默认触发。

- **默认路径**：本仓元开发没有 process owner skill，本文件就是流程。遵循 ROI 判据、外科式改动和下述验证要求，不为定点修改启动头脑风暴、计划编写、计划执行或分支收尾类 skill。
- **ROI 判据**：新增通用机制、流程或抽象前，单个项目的摩擦优先给绕法（见 [docs/workflows.md](docs/workflows.md)），等第二个项目遇到同一问题再推广；已确认的错误或协议矛盾按最小范围修复。每轮审查都冒出新耦合是过拟合信号，不是继续加固的理由；封存案例见 [模式 B 调研](docs/superpowers/specs/2026-09-14-mode-b-chg-design.md)。
- **例外：走 superpowers 完整流程**。新建整个 skill、跨 skill 协议改动或推翻既有架构决策时，依次执行 `brainstorming` → `writing-plans` → `executing-plans`，先出设计稿再动手。
- 除上述例外，不启动外部端到端流程 skill 的流程门，可采用其产物约定；`agent-memory`、环境管理等专项技能可按需使用。设计稿统一放在 `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`。
- **独立审查**：需要第二意见时用 `/adversarial-review`（codex、agy 单方或两方交叉）或直接 `codex exec`；规格改动审查规则与协议，脚本和 hooks 改动审查代码行为，不另套外部 review 流程门。任务写在命令行参数里时必须关闭标准输入（`codex exec … "<任务>" < /dev/null`），否则一直等输入。

## 架构与分发

- `keel` 是 harness 与插件名，`devdocs` 是其文档驱动工作流使用的文档目录与协议命名。`docs/devdocs/`、`devdocs_id` 等路径与字段保留 `devdocs`；改成 keel 属于协议改动，不能作为改名顺手处理。
- 每个 skill 位于 `skills/<name>/SKILL.md`，目录名必须等于 frontmatter 的 `name`；安装按该名称复制整个目录，跨 skill 链接依赖此约定。
- skill 内的 `templates/` 存输出模板或写作指引（`keel doc new` 用的 md 骨架在 `skills/shared/scripts/templates/`），`references/` 存评估标准、rubric 和规则。`skills/shared/` 存共享资源（`constraints.md` / `devdocs-layout.{md,json}` / `scripts/`，后者是 keel 工具源码 `keel.py` 与 `keellib/`），无 SKILL.md，不是 skill，随整包分发。
- 各端共用同一份 `skills/`（主体），适配各在 `adapters/<client>/`，不建 `dist/`。manifest 使用各端主路径，不依赖 legacy 别名；入口与契约见 [adapters/README.md](adapters/README.md)：

  | 客户端 | 分发入口 | 调用形式 |
  | --- | --- | --- |
  | Claude Code | `.claude-plugin/{plugin,marketplace}.json`（`hooks` → `adapters/claude/hooks.json`） | 可用 `/keel:<name>` |
  | Codex | 根 `plugin.json`（Agent Plugins 可移植格式 + `extensions.com.openai`，`hooks` → `adapters/codex/hooks.json`）、`.agents/plugins/marketplace.json` | 可用 `/keel:<name>` |
  | OpenCode（仅 v2） | 根 `package.json`（`main` → `adapters/opencode/plugin.js`，由插件注册 skill 并挂 hooks），`opencode plugin add github:…` 安装 | 可用 `/keel:<name>`（插件注册名带前缀） |
  | Pi | 根 `package.json` 的 `"pi"` 字段，`pi install git:github.com/ab300819/keel-workflow` 安装 | 无命名空间，`/skill:<name>` |
  | agy | `adapters/agy/`，克隆仓库后 `bash adapters/agy/install.sh`，更新拉代码后重跑 | 无命名空间，裸名（如 `pipeline`） |

- 分发按版本号键控：改了 skill、`adapters/` 或 `skills/shared/scripts/` 要发布时，同步升 `.claude-plugin/plugin.json` 与根 `plugin.json` 的 `version`（只有这两份有该字段），否则已安装的项目更新后拿不到改动。
- 不使用 `.codex-plugin/` 兼容回退；根 `plugin.json` 带 `extensions.com.openai` 时该回退整体失效。
- skill 名不带前缀；执行路径中的委托一律用裸名（如「委托 `/agent-memory`」），`keel:` 前缀只用于给人看的文档。
- 编排层委托原子 skill，规则见 constraints `task/delegation-scope`，规范里不点名派活工具；执行前核对当前工具与技能是否可用，缺失时说明受阻步骤并给替代路径，不声称已执行。

## 修改约束

- 外科式修改，只改任务所需内容。共享规格使用工具无关表述，保留客户端元数据和导入约定，不将单一模型的能力假设写成通用保证。
- description 简短说明能力与适用任务，仅在易混淆时加排除项，避免用宽泛关键词抢占无关任务；正文保留目标、边界、验收条件和非显而易见的操作约束，模式细节按需引用。
- **过程保证靠工具，规格只做描述与指引。** 先复用现有工具的能力（git、hcom、已有的 keel 命令与 hook 等）；现有工具保证不了、且过得了 ROI 判据的，再考虑自造或整合；都做不到才写进规格，并且写短。工具已经保证的旧规则，改到时顺手从规格里删薄。规格里只写是什么、何时用、被拦了怎么办，⛔ 不靠加规格文字来约束过程。
- **一条规则只写一处。** 改规则前先 grep 它的复述，先收回真源再改，⛔ 不逐个同步副本。跨 skill 的共性定义按 `skills/shared/constraints.md` 开头的准入规则进共享层（真跨 skill、不属于任何单一 skill、升它的 `spec_version`），其余留在所属 skill 的 SKILL.md 或一份 reference；别处只留名字、链接和本 skill 自己的动作。副本独有的信息先移进真源再删；渲染进用户项目的输出模板不算副本。
- 用户明确的任务范围和已有授权优先于 skill 默认流程；可恢复的范围内编辑与检查持续做到完成。需要新的业务选择或范围外操作时，先准备可审阅结果，再说明具体待决项。若因 skill 暂停，指出实际读取的文件及规则，区分明确要求与自己的推断。

## 验证与交付

- 无统一 build/test/lint 命令。文案修改检查 `git diff --check`；名称、路径或跨文件协议变更另核对受影响的 frontmatter、引用、生产方与消费方。
- 改 `*.py` 后跑 `bash scripts/check-python.sh`（ruff + mypy + 自测，python3 ≥ 3.9）；没有自动兜底，须手动执行。
- 脚本或 hooks 改动做对应语言的语法检查，并用代表性输入验证受影响行为；改 `adapters/` 或 `skills/shared/scripts/checks/` 后跑 `bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh` 及对应 `adapters/<client>/test.*`（agy：`bash adapters/agy/test.sh`）。分发配置改动核对入口、资源路径与客户端加载方式。未能实测的部分明确说明。
- SKILL.md ≤ 500 行，正文 ≤ 24000 字节（agy 加载上限，health-lint `skill/size-cap` 检查）。行为或路由变化用代表性任务检查触发、执行和停止边界；格式检查不能证明行为有效。
- 相关检查通过即交付差异与验证结果；只有新变更、失败或未解决疑点才扩大或重复检查。
- 提交使用 Conventional Commits：`feat/fix/refactor/docs(scope): description`。接受中英文提问，统一中文回复，文档用中文。

## 按任务查阅

- 用户上手与 skill 索引：[README.md](README.md)。
- 调整流程衔接：[docs/workflows.md](docs/workflows.md)。
- 查询架构决策、编号与文件结构：[docs/architecture.md](docs/architecture.md)。
- 修改门控、子代理摘要、Recovery、spec_version、keel 工具、完成门或并行工作区：[skills/shared/constraints.md](skills/shared/constraints.md)。
- 修改 keel 路由或升级入口：[skills/pipeline/SKILL.md](skills/pipeline/SKILL.md)。
- 核对 skill frontmatter 与官方规范：`spec/claude-skill-spec.md`（源 `code.claude.com/docs/en/skills.md`）与 `spec/codex-skill-spec.md`（源 `developers.openai.com/codex/skills.md`）是官方文档副本，抓取日期看 `git log -- spec`。副本会过期，拿不准时重新抓取并覆盖，⛔ 不手改内容。
