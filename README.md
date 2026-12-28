# keel

**keel（龙骨）**——贯穿全船的主承重结构。一套文档驱动开发流程（需求 → 设计 → 测试 → 开发 → 验证）
加配套的质量 / 测试 / 重构 skill，以**插件**形式分发。

兼容 **Claude Code**、**Codex CLI**、**OpenCode**、**Pi**、**agy**（遵循 [Agent Skills](https://agentskills.io) 开放标准）。

> 共 17 个 skill，见[全部 Skill](#全部-skill)。
> 与本仓无依赖的零散独立 skill 在另一个仓（`skills-local`），两者互不阻塞。

---

## 安装

**Claude Code**

```
/plugin marketplace add ab300819/keel-workflow
/plugin install keel@ab300819-keel
```

**Codex CLI**

```bash
codex plugin marketplace add ab300819/keel-workflow
codex plugin add keel@ab300819-keel
```

**OpenCode**（仅 v2，⛔ 不再支持 v1）—— 以插件包安装，skill 与 hooks 一并注册：

```bash
opencode plugin add github:ab300819/keel-workflow
```

**Pi** —— 以 git 包安装，skill 由 Pi 发现、扩展挂 hooks：

```bash
pi install git:github.com/ab300819/keel-workflow
```

**agy** —— 克隆仓库后运行安装脚本（agy 不跟随软链，脚本拷成真实文件再 `agy plugin install`），卸载 `agy plugin uninstall keel`：

```bash
bash adapters/agy/install.sh
```

> ⚠️ 从旧的软链方式迁移：删掉 `~/.config/opencode/skills/` 等目录下指向 keel 的软链——同名时文件系统里的 skill 优先于插件注册的，留着会一直读旧路径。

### 更新

| 端 | 命令 | 更新后 |
|---|---|---|
| Claude Code | `claude plugin marketplace update ab300819-keel`，再 `claude plugin update keel@ab300819-keel` | `/reload-plugins` 或新开会话 |
| Codex CLI | `codex plugin marketplace upgrade ab300819-keel`，再 `codex plugin add keel@ab300819-keel` | 在 `/hooks` 重新信任，再新开会话 |
| OpenCode | `opencode plugin update github:ab300819/keel-workflow` | 重启 OpenCode |
| Pi | `pi update git:github.com/ab300819/keel-workflow` | 新开会话 |
| agy | 在克隆的仓库里 `git pull`，再 `bash adapters/agy/install.sh` | 新开会话 |

从 3.x 更新前先看[升级到 4.0.0](#升级到-400旧项目必读)。

### 调用形式按端不同

| 端 | 形式 | 说明 |
|---|---|---|
| Claude Code | `/keel:pipeline` | 插件命名空间；裸名 `/pipeline` 同样可解析 |
| Codex CLI | `/keel:pipeline` | 同上 |
| OpenCode | `/keel:pipeline` | 插件注册名带 `keel:` 前缀；正文里的裸名委托同样可解析 |
| Pi | `/skill:pipeline` | 无命名空间，不支持冒号命名 |
| agy | `/pipeline` | 无命名空间，用裸名 |

> 本文其余部分一律用**裸名**书写（Pi 上写作 `/skill:<name>`）。Claude Code / Codex / OpenCode 上想显式标归属时加 `keel:` 前缀。
>
### 运行时要求与升级（3.0.0 起）

- 需要 `python3 ≥ 3.9` 与 `bash`；原生 Windows 不支持。已知漏口清单见 [adapters/README.md § 已知漏口](adapters/README.md#已知漏口)。
- 需求条目、用例、任务、缺陷、决策和暂缓项都由 `.keel/bin/keel` 命令写入（SessionStart 自动生成垫片），编号也由它分配，不要手改这些文件。`keel gate report` 汇总门禁命中次数与涉及文件，用于校准档位并反馈给本仓。
- **Codex**：每次升级插件后须在 `/hooks` 重新信任，再开一次新会话。在那之前插件 hook 不生效，项目里的垫片还指向旧版，`git commit` 也可能只警告、不检查。
- **旧项目升到 4.0.0** 要做一次迁移，见[下一节](#升级到-400旧项目必读)。
- 人工专属命令（如 `state accept`）模型无法执行，由你另开一个终端，在项目根目录运行 `.keel/bin/keel state accept`（Claude Code 的 `!` 命令没有控制终端，不可用）。

> ⚠️ 各端适配层在 `adapters/<客户端>/`，只在插件安装路径下生效；入口与契约见 [adapters/README.md](adapters/README.md)。

### 升级到 4.0.0（旧项目必读）

4.0.0 改了文档的存法，不兼容旧格式。新用法有三点不同：

- **编号、表格、追溯不再手写。** AI 只写内容，经 `keel` 命令存成一条条记录；编号由命令分配，01、03 里的表格和整份 04 由记录生成。写错格式、引用了不存在的编号，当场写不进去。
- **一个需求一条分支，修一个小缺陷也要开分支。** 01～05 只活在这条分支上，收尾时删除，主分支只留基线、缺陷、决策、暂缓项、经验和功能日志。用法见 [docs/workflows.md](docs/workflows.md#一个需求从开始到合入)。
- **缺陷、决策、暂缓项没有汇总文件了。** 每条一个文件，清单用 `.keel/bin/keel list bug`（`adr`、`backlog`、`log` 同理）看。归档功能也删了，查旧需求看功能日志里记的提交。

**没迁移之前**：写记录的命令和 `keel next`、`keel trace` 会停下并提示迁移；代码提交不受影响。任务卡、完成门和状态文件的检查也都不生效，每次会话开始时会提醒。暂时不想迁移，可以先接入：对 AI 说「先接入 keel，旧文档以后再迁」，旧文档会原样挪到 `docs/legacy/devdocs/`，新需求马上受检查，旧内容以后按需搬（见[先接入、后迁移](skills/retrofit/references/version-migration.md#先接入后迁移)）。

**怎么迁移**：对 AI 说「请 `/pipeline` 做规范回扫」，它会带你分两步做，每一步写入前都先给你看草稿和报告：

1. 旧文档的改动先提交到主分支。再开一条短分支，把缺陷、决策、暂缓项迁成记录，删掉旧的 01～05，合入主分支。
2. 有没做完的需求，再从主分支开一条需求分支，只迁没做完的部分。已完成的不迁，原文用 git 能取回。

**这几件要人处理**，工具只会报出来：

| 情况 | 你要做的 |
|---|---|
| 同一个旧编号有几处内容不同的定义 | 草稿只取了第一处。对照报告给的位置，是两件事就拆成两条 |
| 报告里「没抽到的」「没认出的」「没抽到的字段」 | 逐条看，要留的补进草稿；原文件会被删除 |
| 保留下来的文档超过体积上限 | 换编号后会再变大，提交会被拦。先把文档拆小 |
| 路径、分支名里带旧编号（如 `docs/T-1/`） | 工具不改路径，提交会被拦。自己给它加上反引号 |

写入后反悔：第一步用命令输出里的 `git restore`；第二步先把迁入的内容单独提交，再 `git revert` 那次提交，然后可以重新迁。完整步骤见[版本迁移](skills/retrofit/references/version-migration.md)。

---


## 我该用哪个？

**不用记 skill，直接说要做什么。** 会话开始时插件会告诉模型该不该由 keel 接手（五端都有）：

- **已接入 keel 的项目**：模型先看当前做到哪一步（`keel next`），再自己去用对应的 skill。你只要求做一步时，做完会说明下一步并问你。
- **没接入的 git 项目**：你第一次提到开发需求、而项目没写明用别的开发流程时，会问一次要不要用 keel，记住后不再问。选择记在 `~/.config/keel/projects.json`（设了 `XDG_CONFIG_HOME` 就在它下面），按项目路径各一条，不写进项目，也不写进 git 配置。想改主意，直接说「用 keel 管这个项目」。

想点名某个 skill 时按下表选，拿不准用 `/pipeline`：

| 你的情况 | 用这个 |
|----------|--------|
| **想让文档和代码分仓（维护开源项目 / 项目待公开）** | `/workspace-topology` |
| 模糊想法、明确需求或大文档 | `/requirements` |
| 明确需求，全新项目，走完整文档流程 | 请 `/pipeline` 初始化新项目 |
| 已有 keel 项目，加新功能 | 请 `/pipeline` 添加功能 |
| 修 Bug | 请 `/pipeline` 修复问题 |
| 重构、还技术债 | keel 项目请 `/pipeline` 重构；其他项目用 `/refactor` |
| **没有 keel 文档，只想按计划/任务直接开发** | `/dev-flow` |
| 接手项目，快速了解 | `/agent-memory`，说「先看看项目」 |
| 已有代码无文档，想规范化 | `/retrofit` |
| 写完代码，文档没跟上 | `/sync` |
| 检查质量 / 周期收尾 | `/verify` / 请 `/pipeline` 周期收尾 |

> **两条开发主线**：重型 `keel`（文档驱动，编号追溯，适合大需求）走 `/pipeline`；轻量 `/dev-flow`（计划/任务直接驱动，契约 → 单卡流程 → 集中审查）适合小项目或无文档场景。各流程的逐步走查见 **[docs/workflows.md](docs/workflows.md)**。

---

## 4 个上手例子

**例 1 — 全新项目，需求已明确**
```
/pipeline 请初始化新项目  # requirements（初始或增量）→ system-design（设计）→ verify（用例设计）→ system-design（拆任务）→ verify（开发就绪）
/dev-workflow         # 说「把剩下的都跑完」：按依赖批量开发，骨架优先 + 分层 TDD
```

**例 2 — 没有文档，直接做个小功能**
```
/dev-flow                # 给它任务描述或计划文档，自动走 契约 → 单卡流程 → 集中审查
```

**例 3 — 接手别人的项目**
```
/agent-memory         # 说「先看看项目」：只读展示项目上下文摘要
/retrofit             # 需要规范化时，建立项目基线（00-baseline.md）
```

**例 4 — 代码写完了，文档没跟上**
```
/sync                 # 核对追溯，找出文档和代码对不上的地方
/verify 请做文档对齐，核对需求、设计和用例
```

---

## 全部 Skill

### 主入口（用户直接调用）

| Skill | 命令 | 用途 |
|-------|------|------|
| 工作流编排器 | `/pipeline` | 顶层入口，10 个入口（init/feature/bugfix/refactor/verify/close/insights/design/backlog/realign） |
| 通用开发流程 | `/dev-flow` | 非 keel 开发执行器：契约先行 + 共用单卡流程 + 整份输入集中审查 |

### keel 流程 Skill（多数由 `/pipeline` 自动调度）

| Skill | 命令 | 用途 |
|-------|------|------|
| 需求编码 | `/requirements` | 把想法、模糊或明确的需求以及大文档整理为 keel 需求条目 → `01-requirements.md` |
| 系统设计与任务拆分 | `/system-design` | 设计 → `02-system-design*.md`，拆任务 → `04-dev-tasks*.md` |
| 开发执行 | `/dev-workflow` | 一卡一上下文先写测试再实现 + 按 F 集中审查（异种模型外审）→ 代码 |
| 测试与验收 | `/verify` | 用例设计 → `03-test-cases.md`，运行与验收 → `05-test-report.md`，文档对齐、开发就绪、清审 |
| 可视化评审 | `/board` | 01/02 → 交互评审页面（浏览器桥双向），意见回流为文档修订 |
| 文档同步 | `/sync` | 核对追溯与偏差，收尾时沉淀经验 |
| Bug | `/bugfix` | 测试先行修复 |
| 暂缓 | `/backlog` | 暂缓池（吸收外部资料归 `/requirements`，沉淀经验归 `/sync`） |
| 改造 / 盘点 | `/retrofit` | 适配 keel；只读代码分析 |

### 独立工具 Skill

| Skill | 命令 | 用途 |
|-------|------|------|
| 规范 | `/standards` | 代码 / 测试 / 技术文档规范：MTE、阈值、命名注释日志、断言与 Mock、覆盖与变异、文档组织五条原则、Review 分级 |
| 重构 | `/refactor` | 系统化重构，测试驱动 |
| 对抗审查 | `/adversarial-review` | 外部 LLM 当第三方（codex、agy，可两方交叉验证）：独立审查计划/设计/代码，或独立出方案、独立调研 |
| 仓库拓扑 | `/workspace-topology` | 声明代码与文档同仓（inline）、代码作子模块（shell），还是代码根在本仓之外只持有引用（linked）；幂等可重入，含单仓→外壳布局的双模式迁移 |
| 自描述 / 记忆 | `/code-self-describe` / `/agent-memory` | 专项工具 |


---

## 语言规则

支持中英文提问；统一中文回复；文档用中文生成。

## 详细文档

- **[docs/workflows.md](docs/workflows.md)** — 各流程逐步走查 + 大型需求最佳实践
- **[docs/architecture.md](docs/architecture.md)** — 治理体系、编号规则、决策记录索引、文件结构（维护者参考）
- 每个 skill 的完整规范见 `skills/<dir>/SKILL.md`；跨 skill 共享约束见 [skills/shared/constraints.md](skills/shared/constraints.md)；本仓维护约定见 [AGENTS.md](AGENTS.md)
