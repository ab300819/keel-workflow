# keel skill 精简摸查报告（agy / Gemini 4 Neon，只读，基线 main 826e24b，2026-12-17）

> 调研员输出，结论是线索不是证据；采用前须按文件:行复核。


## 一、结论

1. **体量实况（已核实）**：`skills/` 共 30 个 skill（加 `shared/`），SKILL.md 合计 **431 KB**、`references/` **471 KB**、`templates/` **380 KB**，仅共享协议 [constraints.md](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md) 就占 **61 KB（645 行）**。
2. **超限盲点（已核实）**：无文件超 500 行，但正文超 agy 24 KB 上限的 SKILL.md 有 **4 个**——一期设计稿（[design.md:18](file:///Users/mason/.paseo/worktrees/1hpcbw3p/roles/docs/superpowers/specs/2026-12-17-roles-consolidation-design.md#L18)）列了 `dev-workflow` / `verify` / `pipeline`，漏了 **`adversarial-review`（正文 25,114 B）**；`system-design`（23.1 KB）和 `requirements`（22.0 KB）紧贴红线。
3. **术语债最重（已核实）**：共检出 15+ 组模糊/碰撞概念，最伤理解的是 **一词多义**（`档` 5 义、`fast` 2 义、`P0~P3` 3 套体系、`health_score/健康度` 3 套且方向相反、`M1/M2` 混指模块与里程碑、`F-001` 混指目标与审查发现、`B4` 在 `verify` 同文件指两件事）和 **规则自相打脸**（`constraints.md:225` 把「制品型 vs 行为型」列为禁用黑话反例，同文件 `L416-570` 却将其设为正式协议词）。
4. **结构性重复与矛盾（已核实）**：检出 12 处明确矛盾（含 `workspace-topology` 无声明是否默认 `inline`、`testing-guide` 禁写标注却强推 `@covers-branch`/`BCA-XXX`、`sync` 低风险是否自动写入、`code-self-describe` 与 `agent-memory` 抢写根 `CLAUDE.md`、`dev-tasks` 漏写 `move` 档等）及大量模板化复述（23 处重复「语言规则」、6 处重复「阶段边界」、`constraints.md` 含 ~7.4 KB 历史辩护散文）。
5. **子指令账本（已核实）**：机械 grep 统计易混入 keel/git/codex CLI 参数；剔除外部 CLI 后，一期范围外的用户面子指令集中于 **`pipeline realign`（14 个）**、**`backlog`（5 个）**、**`agent-memory`（3 个）**、**`code-self-describe`（4 个）**、**`adversarial-review`（3 个）**、**`onboard`（2 个）**、**`sync`（2 个）**、**`compound`（2 个）**、**`insights`（2 个）**、**`workspace-topology`（2 个）**、**`board`（1 个）**、**`codebase-insight`（1 个）**。
6. **辅助类合并空间（推断，供决策）**：17 个非主链路辅助/规范 skill 中，**`ui-orchestrator`**（4.8 KB 纯路由表）、**`codebase-insight`**（多被 `retrofit`/`onboard` 调用）、**`insights`**（绕过 `requirements` 直写 01/02）、**`compound`**（仅收尾用）、**`git-safety` + `commit-convention`**（合计 4 KB）具备较高收拢或降级为 reference 的价值；`workspace-topology`、`adversarial-review`、`board`、`code-quality`、`testing-guide` 边界相对清晰，优先做内部减重与消歧。
7. **分期建议（推断，决策归用户）**：一期可零边界扩张顺带修 **9 项**（立省 ~12–16 KB + 消掉已确认硬矛盾）；二期按「① 协议层 `constraints.md` 瘦身 → ② 零风险硬矛盾修复 + `adversarial-review` 压到 24 KB 内 → ③ 辅助类小 skill 合并/降级 → ④ 辅助类去子指令」四波推进。

---

## 二、摸查数据

> 基线：`/Users/mason/Projects/skills/keel-workflow`，分支 `main`，提交 `826e24b`（已核实）。超限判据按 [health-lint.py:375,395](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/scripts/health-lint.py#L375-L395)：SKILL.md ≤ 500 行（blocker）、去 frontmatter 正文 ≤ 24,000 字节（warning）。

### 2.1 全部 Skill 与共享文档体积及子指令统计（已核实）

| 目录 | SKILL 行 | SKILL 总 B | SKILL 正文 B | 超限 | refs 数 / B | tpls 数 / B | 自有用户面 flag（不含外部 CLI / 跨 skill 调用） |
|---|---:|---:|---:|---|---|---|---|
| **adversarial-review** | 473 | 25,770 | **25,114** | **超正文** | 7 / 60,621 | 1 / 3,538 | 3：`--plan` `--code` `--content`（L44-46） |
| agent-memory | 258 | 13,150 | 12,904 | — | 0 / 0 | 3 / 18,031 | 3：`--update` `--restructure` `--bypass-state-check`（L34-35,125） |
| backlog | 163 | 8,450 | 8,062 | — | 1 / 2,195 | 1 / 522 | 6：`--park` `--note` `--reactivate` `--close` `--supersede` `--list`（L39-44） |
| board | 133 | 7,681 | 7,188 | — | 1 / 11,508 | 1 / 13,098 | 1：`--scope`（L36-37） |
| bugfix *(一期)* | 467 | 15,380 | 15,087 | — | 0 / 0 | 0 / 0 | 1：`realign` 位置子命令（L27） |
| code-quality | 291 | 20,407 | 20,177 | — | 4 / 10,787 | 0 / 0 | 0 |
| code-self-describe | 294 | 10,645 | 10,386 | — | 0 / 0 | 3 / 10,594 | 4：`--init` `--update` `--audit` `--force-code-docs`（L71-75,90） |
| codebase-insight | 209 | 7,057 | 6,697 | — | 0 / 0 | 0 / 0 | 1：`--force`（L37） |
| commit-convention | 57 | 2,384 | 2,075 | — | 0 / 0 | 0 / 0 | 0（`user-invocable: false`） |
| compound | 232 | 8,075 | 7,785 | — | 0 / 0 | 1 / 912 | 2：`--extract-only` `--check`（L49-50） |
| dev-flow *(另会话)* | 190 | 11,153 | 10,908 | — | 0 / 0 | 0 / 0 | 4：`--strict-tdd` `--audit` `--no-commit` `--explore`（L126-129） |
| dev-tasks *(一期吸收)* | 312 | 16,954 | 16,641 | — | 2 / 5,674 | 2 / 8,420 | 0（内部：`--realign` `--backfill-design`，L49,311） |
| **dev-workflow** *(另会话)* | 435 | 35,557 | **33,717** | **超正文** | 9 / 128,278 | 0 / 0 | 协议参数（原文 L79 声明不在用户面，正文仍出现 11 枚自有开关：`--review` `--external-review` `--headless` `--auto-commit` `--single-commit` `--skip-trace` `--fix-suggestions` `--force-code-docs` 等；另 19 枚属 keel CLI；另含孤立 `CLAUDE.md` 3,547 B） |
| doc-organization | 72 | 4,544 | 4,290 | — | 0 / 0 | 0 / 0 | 0 |
| feature *(一期)* | 352 | 18,692 | 18,373 | — | 1 / 6,371 | 1 / 1,232 | 1：`F-XX realign` 位置子命令（L61） |
| git-safety | 37 | 1,576 | 1,328 | — | 0 / 0 | 0 / 0 | 0（`user-invocable: false`） |
| insights | 415 | 14,447 | 14,132 | — | 3 / 4,406 | 0 / 0 | 2：`--url` `--file`（L355,358；内部 `--realign` L361） |
| onboard | 447 | 12,490 | 12,178 | — | 1 / 1,139 | 0 / 0 | 2：`--read` `--update`（L29-30；内部 `--realign` L31） |
| **pipeline** *(一期)* | 420 | 27,035 | **26,658** | **超正文** | 3 / 55,383 | 0 / 0 | 9 位置入口（L66-74）+ `realign` 12 枚 flag：`--scope` `--target` `--dry-run` `--apply` `--fix` `--no-realign` + health 专属 6 枚（L82-96）；另有 `scripts/health-lint.py` 55.9 KB（及未忽略/遗留 `__pycache__/*.pyc` 79.2 KB） |
| refactor | 422 | 13,363 | 13,117 | — | 4 / 8,033 | 0 / 0 | 0 |
| requirements *(一期)* | 374 | 22,242 | 21,956 | 近上限 | 8 / 42,706 | 1 / 13,354 | 2：`--update-design` `--context`（L53-54；内部 `--realign` L374） |
| retrofit | 318 | 14,925 | 14,580 | — | 4 / 16,514 | 2 / 8,595 | 0（内部：`--realign` L27） |
| sync | 290 | 10,493 | 10,188 | — | 6 / 30,505 | 0 / 0 | 2：`--archive` `--release`（L40） |
| system-design *(一期)* | 428 | 23,431 | 23,086 | 近上限 | 10 / 39,025 | 2 / 19,583 | 0（内部：`--realign[=scope]` L62-63） |
| test-cases *(一期吸收)* | 375 | 15,103 | 14,794 | — | 1 / 2,972 | 4 / 22,458 | 0（内部：`--realign` L92） |
| test-run *(一期吸收)* | 296 | 10,733 | 10,400 | — | 0 / 0 | 1 / 3,274 | 5：`--ut` `--it` `--e2e` `--trace` `--affected`（L42-48） |
| testing-guide | 352 | 12,313 | 12,074 | — | 0 / 0 | 17 / 243,524 | 0 |
| ui-orchestrator | 149 | 4,820 | 4,636 | — | 0 / 0 | 0 / 0 | 0 |
| **verify** *(一期)* | 472 | 29,622 | **29,311** | **超正文** | 3 / 10,487 | 2 / 12,933 | 7：`--docs` `--impl` `--live` `--ui` `--readiness` `--schema-drift` `--review-drain`（L28-32,51-57；另有 6 枚二级参数写明不暴露但仍挂在 L61） |
| workspace-topology | 230 | 12,600 | 12,221 | — | 2 / 34,579 | 0 / 0 | 3 位置入口 + 2 flag：`migrate --to --mode`（L34） |
| `shared/constraints.md` | 645 | 61,078 | — | — | — | — | 共享协议 SSOT（占全库最高单文件文档体量） |
| `shared/devdocs-layout.md` | 112 | 6,133 | — | — | — | — | `docs/devdocs/` 布局清单 |

### 2.2 17 个辅助/规范类 Skill 职责重叠与收拢评估（事实 + 推断）

| Skill | 类别 | 当前核心产出 / 作用（已核实） | 重叠对象与事实依据 | 二期处置候选（推断） |
|---|---|---|---|---|
| `codebase-insight` | 只读代码盘点 | 写 `docs/codebase-insight.md`（仓库外层，不入 `devdocs/`，且自造 `schema_version`） | 主要被 `retrofit`（[SKILL.md:184](file:///Users/mason/Projects/skills/keel-workflow/skills/retrofit/SKILL.md#L184)）、`onboard`（[SKILL.md:112](file:///Users/mason/Projects/skills/keel-workflow/skills/onboard/SKILL.md#L112)）、`system-design`（[SKILL.md:391](file:///Users/mason/Projects/skills/keel-workflow/skills/system-design/SKILL.md#L391)）调用 | **候选 A**：降级为 `retrofit` 或 `shared` 的 reference（按需产出 `codebase-insight.md`）；或保留独立但与 `onboard` 合并为「项目认知」skill |
| `onboard` | 交接上下文 | 写 `docs/devdocs/00-context.md`（汇总 01/02/04 + `codebase-insight` + git 状态） | 与 `codebase-insight`（模块/接口/技术栈）、`agent-memory`（约定/命令/状态）、`sync`（进度报告 `00-progress-report.md`）三方重叠（[onboard/SKILL.md:148-268](file:///Users/mason/Projects/skills/keel-workflow/skills/onboard/SKILL.md#L148-L268)） | **候选**：并入 `sync`（作为收尾/交接视图）或与 `codebase-insight` 合并；保留 `--read` 直接读现有文件无需专门 skill |
| `retrofit` | 老项目接入/迁移 | 建 `00-baseline.md` 或迁移无 `spec_version` 旧文档 | 与 `pipeline realign` 靠 frontmatter 有无分界（[retrofit/SKILL.md:40](file:///Users/mason/Projects/skills/keel-workflow/skills/retrofit/SKILL.md#L40)）；首步委托 `codebase-insight`，末步委托 `workspace-topology` + `agent-memory` | **保留独立**（一次性重场景），但可吸收 `codebase-insight` 作为其子能力，剥离已极少触发的版本迁移细则到 reference |
| `insights` | 外部参考转需求 | 分流为 01 需求 / 02 ADR / `patterns/` / 丢弃，写 `05-insights.md` 变更日志 | **强烈重叠**：绕过 `requirements` 直接写 01（[requirements/SKILL.md:308](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L308)），绕过 `system-design` 直写 02 ADR（[insights/SKILL.md:272](file:///Users/mason/Projects/skills/keel-workflow/skills/insights/SKILL.md#L272)），又重复 `feature` 的架构变更判定表（[insights/SKILL.md:388-399](file:///Users/mason/Projects/skills/keel-workflow/skills/insights/SKILL.md#L388-L399)） | **高优先合并候选**：降级为 `requirements` 的 `references/external-insights.md`（归 BA 入口），删除独立 skill 与绕道写 01/02 的双轨逻辑 |
| `compound` | 周期经验沉淀 | 写 `docs/devdocs/patterns/*.md` 和 `verify-blindspots.md` | 仅在 `sync` 后 / `pipeline close` / `dev-workflow` 批末触发（[compound/SKILL.md:40,191-193](file:///Users/mason/Projects/skills/keel-workflow/skills/compound/SKILL.md#L40)），体量仅 8 KB | **合并候选**：并入 `sync`（作为收尾沉淀步骤，对应 `pipeline close` 收拢为单步），或保持极简独立 |
| `sync` | 状态同步与归档 | 校验追溯矩阵「变更来源」、审孤立编号、归档 01~04、产 `00-progress-report.md` | 追溯/孤立编号与 `verify` 交叉复用（[verify/SKILL.md:141,416-417](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L141)）；与 `compound`、`onboard` 同属 `close` 链路 | **保留独立**（台账/归档维护者），可吸收 `compound`（和/或 `onboard` 生成）收拢「收尾/维护」角色 |
| `backlog` | 暂缓项池 | 薄封装 `.keel/bin/keel backlog <subcmd>` + 长说明模板（8.4 KB） | 6 个 `--flag` 与 keel CLI 子命令 1:1 重复（[backlog/SKILL.md:39-44](file:///Users/mason/Projects/skills/keel-workflow/skills/backlog/SKILL.md#L39-L44)） | **保留但去 flag**（自然语言直译为 `keel backlog` 命令），或将极简用法并入 `constraints.md § keel 工具` + `pipeline` |
| `board` | 01/02 可视化评审 | 生成本地 HTML + chrome-devtools 回写 01/02 | 与 `requirements`/`system-design` 交互评审互补，无明显重叠 | **保留独立**（独立工具链与 MCP 依赖，不宜并入主角色增重） |
| `agent-memory` | 项目根记忆维护 | 维护 `AGENTS.md` / `CLAUDE.md` / `.claude/rules/devdocs-state.md` | 与 `code-self-describe` 在**项目根 `CLAUDE.md`** 写权冲突（见 §4.2）；与 `workspace-topology` 共享 `AGENTS.md` 文件（frontmatter vs 正文） | **保留独立**，划清根 `CLAUDE.md` 唯一写权 |
| `code-self-describe` | 模块 CLAUDE.md + 文件头注释 | 写模块级 `CLAUDE.md` 和 `INPUT/OUTPUT/POS` 头部注释 | 与 `agent-memory` 抢写根 `CLAUDE.md`（[code-self-describe/SKILL.md:120-122](file:///Users/mason/Projects/skills/keel-workflow/skills/code-self-describe/SKILL.md#L120-L122)）；高度绑定 Claude Code 目录加载特性（违背工具无关） | **候选**：若仍需此能力，改为可选独立 skill 且移出根 `CLAUDE.md` 写权；否则降级为 `dev-workflow` 可选 reference 或迁出至 `skills-local` |
| `workspace-topology` | 仓库布局（inline/shell/linked） | 维护 `AGENTS.md` frontmatter `workspace:` 块、N+1 仓提交、迁移 | 协议独立、跨多 skill 消费，无功能重叠 | **保留独立**，修复自身 stale 矛盾（见 §4.2） |
| `code-quality` | 编码规范 SSOT | MTE、核心阈值表、命名/注释/日志/错误/安全/Review 分级 | 与 `system-design` 重复 MTE 原则表、安全约束；与 `refactor` 重复重构手法表 | **保留独立**（规范类被多角色引用，符合一期判据） |
| `testing-guide` | 测试规范 SSOT | 核心阈值表、断言、骨架、BCA、8 语言 243 KB 模板 | 骨架生成与 `dev-tasks` 职责口径打架；BCA 规则与自身「禁写标注」自相矛盾 | **保留独立**，修复内部矛盾，考虑将 243 KB 模板改为外链或精简 |
| `doc-organization` | 文档信息组织 5 原则 | 4.5 KB 纯方法论，零 keel 依赖 | 被 `system-design:261`、`constraints.md:230` 引用；按 [AGENTS.md:5](file:///Users/mason/Projects/skills/keel-workflow/AGENTS.md#L5) 零依赖独立 skill 原属 `skills-local` | **候选**：保持轻量独立，或降级为 `shared` reference（仅 4.5 KB） |
| `adversarial-review` | 外部第三方对抗审查 | 编排 codex / agy 独立审查、交叉验证、收敛熔断 | 底层 `external-reviewer-integration.md` 被 `dev-workflow` S9 Phase 4 复用；SKILL.md 正文 25.1 KB 已超 24 KB 限 | **保留独立**，必须先删内部重复约束把正文压回 ≤ 24 KB，消歧 `F-001` 与 `health_score` |
| `ui-orchestrator` | 外部 UI skill 路由 | 仅 4 行外部 UI skill 表格 + 安装检查（4.8 KB，其中 1 KB 是 3 段对话示例） | 极薄路由壳；被 `dev-workflow` / `system-design` / `refactor` 引用 | **高优先降级候选**：降级为 `shared` 或 `system-design`/`dev-workflow` 的 20 行 reference（减少 1 个独立 skill） |
| `refactor` | 重构工作流 | 范围审查 → 补测 → 小步重构 → 不可测则转 `retrofit` 重写 | 规则大量复述 `code-quality`（Code Smells / MTE / 重构表）和 `testing-guide`（80% 阈值 / 金字塔，已被 `testing-guide:54` 标为待清镜像）；`dev-workflow` 已有 `move` 档与重构路径 | **候选**：大幅去重瘦身（删 80% 与 MTE 镜像），或评估并入 `dev-workflow` / `dev-flow` 作为重构场景 reference |
| `commit-convention` + `git-safety` | Git 规范（`user-invocable: false`） | 2.4 KB 提交格式 + 1.6 KB `git mv/rm` | 合计仅 3.96 KB，均不可直接调用且只被开发/修复/改造类引用；与 `dev-workflow` 自带提交格式（[dev-workflow/SKILL.md:350-378](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L350-L378)）并行 | **合并候选**：合并为一个 `git-conventions`（4 KB）或降级为 `shared` / `code-quality` reference（减 2 个 skill） |

---

## 三、模糊概念清单

> 每项标明类别：**一词多义 / 同义多词 / 自造黑话 / 无定义缩写**，附 `文件:行` 与原文片段（均为已核实事实）。

### 3.1 一词多义（最易导致误读与误路由）

1. **`档`（5 种不同含义共用一字）**
   - AC 义务列：[constraints.md:421](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L421) `AC 的 档 列决定执行与覆盖义务`（空 / `可执行` / `人工`）
   - 独立审查时机：[constraints.md:551](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L551) `review_profile 四档`（`fast`/`guarded`/`audit`/`move`）
   - 交互详略：[requirements/SKILL.md:75](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L75) `快速档（ceremony: fast）`
   - Feature 流程深度：[pipeline/SKILL.md:156](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L156) `档位：Lite / Standard / Deep`
   - 模型档位与门档位：[dev-workflow/SKILL.md:193](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L193) `模型分档`；[constraints.md:645](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L645) `调低门档位`
2. **`fast`（2 个独立维度的同名枚举值）**
   - `ceremony: fast` = 少问用户（[constraints.md:153](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L153)）
   - `review_profile: fast` = 延后独立审查（[constraints.md:155,554](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L155)）
   - 两处枚举挨着写在同一对象 `normalized_intent` 中，极易混用为「fast 就不审也不问」。
3. **`health_score` / `健康分` / `健康度`（3 套完全不同的机制，且高低方向相反）**
   - `adversarial-review`：[SKILL.md:318,289](file:///Users/mason/Projects/skills/keel-workflow/skills/adversarial-review/SKILL.md#L318) `health_score = Σ(finding_score)`，**越低越好**（「健康分未下降」触发熔断）
   - `sync`：[health-scoring.md:17](file:///Users/mason/Projects/skills/keel-workflow/skills/sync/references/health-scoring.md#L17) `健康度 = 已覆盖项 / 总检查项 × 100%`，**越高越好**
   - `pipeline --scope=health`：[pipeline/SKILL.md:89](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L89) 文档健康度审查（`health-lint.py` 报 blocker/warning，无百分比总分）
   - 更糟的是 [constraints.md:58,547](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L58) 写着 `verify P 级评分、health score 不提升；理由是 verify 私有评估模型`，而 `verify` 实际**根本没有** `health_score`。
4. **`P0 / P1 / P2 / P3`（3 套混用体系，且 `verify` 自己都在混）**
   - 优先级（P0 最高）：`requirements`（[SKILL.md:235](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L235)）、`dev-tasks`（[SKILL.md:171](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L171)）、`test-cases`（[SKILL.md:318](file:///Users/mason/Projects/skills/keel-workflow/skills/test-cases/SKILL.md#L318)）、`refactor`（[SKILL.md:124](file:///Users/mason/Projects/skills/keel-workflow/skills/refactor/SKILL.md#L124)）
   - 缺陷严重度（P0 最高）：`bugfix`（[SKILL.md:233](file:///Users/mason/Projects/skills/keel-workflow/skills/bugfix/SKILL.md#L233) `严重程度 | P0 / P1 / P2`）
   - 审查问题严重度（P1 最高、无 P0）：`verify`（[SKILL.md:332](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L332)）与 `adversarial-review`（[SKILL.md:108](file:///Users/mason/Projects/skills/keel-workflow/skills/adversarial-review/SKILL.md#L108)）——但 [verify/SKILL.md:332](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L332) 和 [p-severity-rubric.md:31](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/references/p-severity-rubric.md#L31) 表头自己又写成 `优先级`；同文件 B2（[verify/SKILL.md:171-175](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L171-L175)）又改用 `Blocker / Warning`；`code-quality`（[SKILL.md:260](file:///Users/mason/Projects/skills/keel-workflow/skills/code-quality/SKILL.md#L260)）则宣称 `[Blocker]/[Suggestion]/[Question]/[Nice]` 为全仓元语义权威。
5. **`F-001` 前缀碰撞**
   - keel 主链路：`F-XXX` = 目标/功能（[requirements/SKILL.md:190](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L190)）
   - `adversarial-review`：`F-001, F-002` = Finding 发现编号（[adversarial-review/SKILL.md:107,132,223](file:///Users/mason/Projects/skills/keel-workflow/skills/adversarial-review/SKILL.md#L107)）
6. **`M1 / M2` 缩写碰撞**
   - `system-design`：`M1 / M2 / M3` = 模块编号（[system-design/SKILL.md:264](file:///Users/mason/Projects/skills/keel-workflow/skills/system-design/SKILL.md#L264) `模块编号（M1 / M2 …）`）
   - `verify` & `requirements`：`M1 / M2` = 里程碑（[verify/SKILL.md:317](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L317) `M1 的任务依赖 M2 的任务`）
   - `retrofit`：`M1-M4` = 版本迁移步骤（[retrofit/SKILL.md:166](file:///Users/mason/Projects/skills/keel-workflow/skills/retrofit/SKILL.md#L166)）
7. **`T1 / T2 / T3` 缩写碰撞**
   - `adversarial-review` & `dev-workflow`：外部审查通道降级链（`T1 codex CLI / T1b / T2 codex-mcp / T3 Task`，[adversarial-review/SKILL.md:128-146](file:///Users/mason/Projects/skills/keel-workflow/skills/adversarial-review/SKILL.md#L128-L146)）
   - `board`：浏览器桥接传输降级链（`T1 new_page MCP / T2 导出 JSON / T3 对话`，[board/SKILL.md:63,71,120](file:///Users/mason/Projects/skills/keel-workflow/skills/board/SKILL.md#L63)）
8. **`B4` 在 `verify` 内同号二义（硬错）**
   - [verify/SKILL.md:199](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L199)：`### B4：实际交互验证（--live，可选）`
   - [verify/SKILL.md:347](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L347) 与 [verify-report.md:142](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/templates/verify-report.md#L142)：`### B4. IT 断言完备性`（`触发 IT 断言完备性检查时必须填写 B4`）
9. **`S1~SN` 步骤编号碰撞**
   - `dev-workflow` `S1~S12`、[adversarial-review/SKILL.md:56](file:///Users/mason/Projects/skills/keel-workflow/skills/adversarial-review/SKILL.md#L56) `S1~S6`、[board/SKILL.md:42](file:///Users/mason/Projects/skills/keel-workflow/skills/board/SKILL.md#L42) `S1~S7`；在 `verify` 与 `dev-workflow` 交叉引用时需靠上下文猜是哪家的 `S`。

### 3.2 同义多词（同一概念多个名字）

| 概念 | 混用的名称与出处 |
|---|---|
| 交互详略快速模式 | `ceremony: fast` / `快速档`（[requirements/SKILL.md:75](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L75)）vs `快速通过意图`（同文件 [L112,163,183,286-287](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L112)） |
| Feature 三档 | `Lite / Standard / Deep`（[pipeline/SKILL.md:158-160](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L158-L160)）vs `轻量模式 / 完整模式 / 深度模式`（[feature/SKILL.md:68-70](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L68-L70)）vs `标准档`（[feature/SKILL.md:116](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L116)）vs `mode: lite \| full` 漏 `deep`（[feature/SKILL.md:331](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L331)） |
| 需求 `F-XXX` 名称 | `目标`（[constraints.md:412](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L412)）vs `功能`（[feature/SKILL.md:118,291](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L118)、[bugfix/SKILL.md:136,231](file:///Users/mason/Projects/skills/keel-workflow/skills/bugfix/SKILL.md#L136) `关联功能` vs [L273](file:///Users/mason/Projects/skills/keel-workflow/skills/bugfix/SKILL.md#L273) `关联目标`、[onboard/SKILL.md:153](file:///Users/mason/Projects/skills/keel-workflow/skills/onboard/SKILL.md#L153)） |
| 独立代码审查 | `对抗式验证`（[verify/SKILL.md:33](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L33)、[dev-workflow/SKILL.md:254](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L254)）vs `独立审查`（[constraints.md:552](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L552)）vs `外部对抗审查` / `外审` / `embedded-headless`（[verify/SKILL.md:35,429](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L35)） |
| 规范版本号 | `spec_version`（A/B 类产物，[constraints.md:315](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L315)）vs `schema_version`（`codebase-insight`，[SKILL.md:111](file:///Users/mason/Projects/skills/keel-workflow/skills/codebase-insight/SKILL.md#L111)） |
| 无需写测试的需求 | `制品型 AC` / `带档 AC`（[constraints.md:426](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L426)）vs `非编码类任务`（[dev-tasks/SKILL.md:179](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L179)）vs 存量 `CON-XXX`（[constraints.md:436](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L436)） |
| 验收契约 | `Sprint Contract`（[dev-workflow/SKILL.md:99](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L99)、[pipeline/SKILL.md:211](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L211)）vs `Execution Contract`（[dev-flow/SKILL.md:40,77](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-flow/SKILL.md#L40)） |

### 3.3 自造术语与非通用缩写（对新读者不直观）

- **`制品型 AC` / `行为型 AC`**：出现在 8 个 SKILL.md（[constraints.md:416,425-426,568-570](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L416) 等）——但 [constraints.md:225](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L225) 自己把「制品型需求 vs 行为型需求」列为反例（「用户没有这套词汇表；他自己给的『非编码类任务』既准确」）。
- **`ceremony`**：[constraints.md:153](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L153)、[feature/SKILL.md:49](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L49)、[requirements/SKILL.md:75](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L75)、[system-design/SKILL.md:129](file:///Users/mason/Projects/skills/keel-workflow/skills/system-design/SKILL.md#L129) 等——可用「确认详略」或「交互详略」替代。
- **`自适应 Harness 深度` / `最小可行 Harness`**：[pipeline/SKILL.md:152,164](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L152)——同文件 [L338](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L338) 又写「不引入额外术语」。
- **`A 类主链路` / `B 类旁路` / `restructuring` / `additive`**：[pipeline/SKILL.md:202,217,363](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L202)、[constraints.md:197,315](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L197)——未在主文档定义 A/B 类含义（定义藏在 `pipeline/references/realign.md:56`）。
- **`质量地板`**：[constraints.md:563](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L563)、[dev-workflow/SKILL.md:243](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L243)、[dev-flow/SKILL.md:61](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-flow/SKILL.md#L61)——实为「每任务必过 5 条底线」。
- **`Sprint Contract`**：[pipeline/SKILL.md:211,220](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L211)、[dev-workflow/SKILL.md:99](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L99)——两处说法还不同：`pipeline:211` 称它由 `test-cases` 产出，`dev-workflow:99` 称它由 S1.5 Test Agent 生成！
- **`Inversion 问询`**：[constraints.md:46](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L46) 与 6 个 skill frontmatter `patterns: [inversion]`——正文从未解释什么叫 Inversion。
- **`K1~K5`**（[constraints.md:636-640](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L636-L640)、[verify/SKILL.md:300](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L300)）、**`L1 台账 / L2 证据 / L2 yaml`**（[constraints.md:603,620](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L603)、[verify/SKILL.md:435](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L435)）、**`embedded-headless`**（[verify/SKILL.md:35,429](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L35)）、**`drain` / `清审`**（[constraints.md:596](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L596)）、**`垫片`**（[constraints.md:633](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L633)）、**`注错记录`**（[constraints.md:583](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L583)）、**`表征测试`**（[constraints.md:557,565](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L557)）、**`自分形架构`**（[code-self-describe/SKILL.md:27](file:///Users/mason/Projects/skills/keel-workflow/skills/code-self-describe/SKILL.md#L27)）、**`TAR` / `MTE` / `BCA`**——在多处使用点未给一句大白话解释。

---

## 四、重复与矛盾清单

### 4.1 已核实的直接矛盾（12 处）

| # | 矛盾主题 | 甲方（文件:行） | 乙方（文件:行） |
|---|---|---|---|
| C1 | **无 `workspace:` 声明是否默认 `inline`** | [workspace-topology/SKILL.md:19,194](file:///Users/mason/Projects/skills/keel-workflow/skills/workspace-topology/SKILL.md#L19) 表写 `` `inline`（缺省） ``、「都没有 → `inline`，零影响」 | [workspace-topology/SKILL.md:38-51](file:///Users/mason/Projects/skills/keel-workflow/skills/workspace-topology/SKILL.md#L38-L51) 与 [constraints.md:377](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L377) 写「`inline` 不是兜底默认…无声明就问用户，⛔ 不做自动判定」 |
| C2 | **「制品型/行为型」禁用 vs 正式使用** | [constraints.md:225](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L225) 反例：「制品型需求 vs 行为型需求——用户没有这套词汇表」 | [constraints.md:416,425-426,496,568-570](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L416) 及 8 个 SKILL.md 仍以「行为型/制品型 AC」为正式术语 |
| C3 | **测试代码禁写标注 vs 强写 `@covers-branch` & `BCA-XXX`** | [testing-guide/SKILL.md:114,126](file:///Users/mason/Projects/skills/keel-workflow/skills/testing-guide/SKILL.md#L114) 与 [code-quality/SKILL.md:120](file:///Users/mason/Projects/skills/keel-workflow/skills/code-quality/SKILL.md#L120) 禁测试代码写标注；[constraints.md:486](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L486) 白名单无 `BCA` | [testing-guide/SKILL.md:230-231,251,256-258](file:///Users/mason/Projects/skills/keel-workflow/skills/testing-guide/SKILL.md#L230-L231) 强制写 `@covers-branch` 标注与 `BCA-XXX` 编号 |
| C4 | **谁生成测试骨架代码** | [testing-guide/SKILL.md:182](file:///Users/mason/Projects/skills/keel-workflow/skills/testing-guide/SKILL.md#L182) `骨架生成 \| /dev-tasks \| 测试用例 \| 测试骨架代码` | [dev-tasks/SKILL.md:160](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L160) `⛔ 禁止继续：文档阶段不得产出实现代码`；骨架在 [dev-workflow/SKILL.md:100](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L100) S2-S3 |
| C5 | **谁产出 `Sprint Contract`** | [pipeline/SKILL.md:211,303](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L211) 称 `test-cases` 产出 Sprint Contract | [dev-workflow/SKILL.md:99,176](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L99) 称 S1.5 Test Agent 生成 Sprint Contract（`test-cases/SKILL.md` 全文甚至未出现 Sprint Contract） |
| C6 | **`verify` `B4` 编号双义** | [verify/SKILL.md:199](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L199) `B4：实际交互验证（--live）` | [verify/SKILL.md:347](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L347) & [verify-report.md:142](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/templates/verify-report.md#L142) `B4. IT 断言完备性` |
| C7 | **`sync` 低风险是否免确认 & 追溯 ✅ 判据 & 改生成区** | [sync/SKILL.md:169](file:///Users/mason/Projects/skills/keel-workflow/skills/sync/SKILL.md#L169)「用户未确认时不更新文档」、[L251](file:///Users/mason/Projects/skills/keel-workflow/skills/sync/SKILL.md#L251)「批量确认」；[test-cases/SKILL.md:230](file:///Users/mason/Projects/skills/keel-workflow/skills/test-cases/SKILL.md#L230) `✅` 需「测试通过」；[constraints.md:638](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L638) K2 禁手改 04 生成区 | [absorb-mode.md:13,35,40-43](file:///Users/mason/Projects/skills/keel-workflow/skills/sync/references/absorb-mode.md#L35-L43)「无需确认」自动改 04「测试结果」/检查清单，且仅凭「测试文件存在」就把 03 翻 `✅` |
| C8 | **项目根 `CLAUDE.md` 写权冲突** | [agent-memory/SKILL.md:3,13,195](file:///Users/mason/Projects/skills/keel-workflow/skills/agent-memory/SKILL.md#L3) 根 `CLAUDE.md` 归 `agent-memory`（`@AGENTS.md` + 用户补充区） | [code-self-describe/SKILL.md:50,120-122,207](file:///Users/mason/Projects/skills/keel-workflow/skills/code-self-describe/SKILL.md#L120-L122) 声称 Init/Update 会创建、追加、向上传播更新「项目根 CLAUDE.md」 |
| C9 | **接口命名禁 `I` 前缀 vs 强制 `I*(§)`** | [code-quality/SKILL.md:82](file:///Users/mason/Projects/skills/keel-workflow/skills/code-quality/SKILL.md#L82) `禁 I 前缀（IFoo）等类型编码，除非项目既有惯例` | [system-design/SKILL.md:327](file:///Users/mason/Projects/skills/keel-workflow/skills/system-design/SKILL.md#L327) & [verify/SKILL.md:121](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L121) 强门控 `改写为 I*(§章节号) 引用`（缺 `I` 前缀会被 verify 判 P1） |
| C10 | **`dev-tasks` 漏 `move` 档 & 错归档路径** | [dev-tasks/SKILL.md:211](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L211) 只列 `fast \| guarded \| audit`；[L106](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L106) 写归档到 `04-dev-tasks-archive.md` | [dev-tasks/SKILL.md:137](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L137) & [constraints.md:551](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L551) 有四档含 `move`；[devdocs-layout.md:61](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/devdocs-layout.md#L61) 归档在 `archive/04-dev-tasks-archive.md` |
| C11 | **`insights` 降级日志 vs 遗留全量模板 & 漏 REQ** | [insights/SKILL.md:130](file:///Users/mason/Projects/skills/keel-workflow/skills/insights/SKILL.md#L130) `05-insights.md 降级为变更日志，不重复需求内容`；[L269](file:///Users/mason/Projects/skills/keel-workflow/skills/insights/SKILL.md#L269) `⛔ 新增 F 必须有对应 REQ` | [insights/SKILL.md:151-200](file:///Users/mason/Projects/skills/keel-workflow/skills/insights/SKILL.md#L151-L200) 仍保留完整详表模板；[L99-102](file:///Users/mason/Projects/skills/keel-workflow/skills/insights/SKILL.md#L99-L102) 转化流程只写生成 F 和 AC，漏了 REQ |
| C12 | **计数阈值禁令 vs 多处残留硬数字 & Deep 传旧 `--review`** | [constraints.md:215](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L215) `⛔ 不得用条数、行数、比例等计数规则代替判断`；[dev-workflow/SKILL.md:136](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/SKILL.md#L136) 审查时机归 `review_profile` | [feature/SKILL.md:318](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L318) `>3 目标`、[requirements/SKILL.md:205,286](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L205) `>300 行` / `3 题`、[test-cases/SKILL.md:169](file:///Users/mason/Projects/skills/keel-workflow/skills/test-cases/SKILL.md#L169) `≤15 个且 ≤200 行`；[feature/SKILL.md:244,296](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L244) & [pipeline/SKILL.md:210](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L210) 仍对 `dev-workflow` 传旧 `--review`；[feature/references/full-mode-steps.md:11,24](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/references/full-mode-steps.md#L11) 仍在扫描 T 最大编号（违背 [dev-tasks/SKILL.md:172](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L172)） |

> 附两处单文件内小瑕疵（已核实）：
> - [bugfix/SKILL.md:209](file:///Users/mason/Projects/skills/keel-workflow/skills/bugfix/SKILL.md#L209) 用 `--testNamePattern="Bug fix"`，但 [L177-178](file:///Users/mason/Projects/skills/keel-workflow/skills/bugfix/SKILL.md#L177-L178) 规定测试名不带 `"Bug fix"`；[L145](file:///Users/mason/Projects/skills/keel-workflow/skills/bugfix/SKILL.md#L145) 遗留维护备注 `bugfix/SKILL.md 已近 500 行硬限，本段为等量替换，勿再扩写`。
> - [requirements/SKILL.md:301](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L301)、[dev-tasks/SKILL.md:81-84,198-200](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L81-L84) 存在空标题/空检查列表；[constraints.md:169](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L169) `- task/blocker-propagation` 粘在行尾缺换行；[pipeline/references/realign.md:32](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/references/realign.md#L32) 写「只需记住 2 个命令」实际列了 3 个，且与 [constraints.md:331,333](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L331)「用户面只承认 `/pipeline realign`」冲突。

### 4.2 高频结构性重复（已核实）

1. **`## 语言规则` / `## Language`**：23 个 SKILL.md 各写一遍（合计 **1,971 B**），完全一致的 3 句话。
2. **`yaml-summary-v1` 信封整块复制**：16 个 SKILL.md 重复贴完整 YAML envelope（含通用字段 `skill/status/blockers/output_files/new_ids/next_recommended`），而 [constraints.md:79-119](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L79-L119) 已是真源（`requirements`、`verify`、`backlog` 已改成只列 `summary.details` 私有表）。
3. **单文件内部重复**：
   - [pipeline/SKILL.md:192-202](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L192-L202)（入口详解表）与 [L352-364](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L352-L364)（Skill 协作表）高度重复（**1,104 B**）；[L152-165](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L152-L165) 重复 [feature/SKILL.md:66-70](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L66-L70)（**1,295 B**）；[L346-350](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L346-L350) 重复同文件 [L254-294](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L254-L294)（**255 B**）。
   - [adversarial-review/SKILL.md:371-410](file:///Users/mason/Projects/skills/keel-workflow/skills/adversarial-review/SKILL.md#L371-L410)（`## 约束` 检查列表）逐条复述 S1~S6 与熔断章节已写规则（**2,956 B**）。
   - [sync/SKILL.md:154-162,239-247](file:///Users/mason/Projects/skills/keel-workflow/skills/sync/SKILL.md#L154-L162) 两次重复 [L36-46](file:///Users/mason/Projects/skills/keel-workflow/skills/sync/SKILL.md#L36-L46)（**446 B**）。
   - [onboard/SKILL.md:394-405](file:///Users/mason/Projects/skills/keel-workflow/skills/onboard/SKILL.md#L394-L405) 重复 [L27-32](file:///Users/mason/Projects/skills/keel-workflow/skills/onboard/SKILL.md#L27-L32)（**250 B**）。
4. **跨文件规则镜像**：
   - `阶段边界约束（文档阶段不得产出实现代码）` 在 6 个 SKILL.md 逐字复述（`pipeline:324` / `requirements:229` / `system-design:323` / `test-cases:302` / `dev-tasks:160` / `retrofit:228`）。
   - `frontmatter 三字段门控` 在 4 个 SKILL.md 复述（`requirements:106,231`（同文件写两遍！）/ `system-design:329` / `test-cases:304` / `dev-tasks:163`）。
   - `MTE 原则表` 在 `code-quality:22-30` 与 `system-design:268-276` 双写；`覆盖率 ≥80%` 在 `refactor:33,74,81,218,250,271,281` 与 `onboard:236` 镜像（[testing-guide/SKILL.md:54](file:///Users/mason/Projects/skills/keel-workflow/skills/testing-guide/SKILL.md#L54) 已登记未清）。
   - [constraints.md](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md) 内嵌 **40 行 / 7,428 B** 历史复盘与设计辩护引文（`> 依据：layout.v2 挂了三个多月...`、`> 为什么划这条线...` 等），加上纯理念/历史段（Header 3.5 KB + §4 FUTURE 1.8 KB + §9 分层记忆 2.1 KB + §11 作用域匹配 2.9 KB + 差异点与跳过项 1.1 KB = **11.4 KB**），总计约 **18–19 KB** 并非运行时必须加载的协议规则。

---

## 五、简化方案

> 遵循 [AGENTS.md:11-13,41-42](file:///Users/mason/Projects/skills/keel-workflow/AGENTS.md#L11-L13)（外科式改动、规则唯一真源、过程靠工具）并与一期设计稿（[design.md](file:///Users/mason/.paseo/worktrees/1hpcbw3p/roles/docs/superpowers/specs/2026-12-17-roles-consolidation-design.md)）严格兼容。以下均是候选方案，**不做决定，决定归用户**。

### A. 一期范围内可顺带做的（仅触及一期本来就要改的文件）

| 编号 | 做什么 | 依据（文件:行） | 预计收益 | 风险 |
|---|---|---|---|---|
| **P1-1** | **修 `verify` 内部硬错与严重度统一**：合并 `B4` 编号冲突（将 `--live` 与 IT 断言完备性分号或拆进对应 reference）；把 B2 `Blocker/Warning`、P1-P3「优先级」表头统一为「问题严重度 P1/P2/P3」 | [verify/SKILL.md:171-175,199,332,347](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L171-L175)、[verify-report.md:142](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/templates/verify-report.md#L142)、[p-severity-rubric.md:5,31](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/references/p-severity-rubric.md#L5) | 消 1 处硬错 + 减少 2 套混用严重度词 | 低（纯 `verify` 内部对齐） |
| **P1-2** | **删 `pipeline` 内部重复表与过期口径**：删重复的 `Skill 协作` 表（保留 `入口详解` 表）、删重复的 `自适应 Harness 深度` 表（只留指向 `feature` 的一句）、删 `编排约束（子 Agent）` 重复块、修正 `Sprint Contract` 归属（不在 `test-cases` 而在 `dev-workflow` S1.5）、修正 Deep 传 `--review` 改为通过 `review_profile` 表达 | [pipeline/SKILL.md:152-165,210-211,303,346-366](file:///Users/mason/Projects/skills/keel-workflow/skills/pipeline/SKILL.md#L152-L165)、[feature/SKILL.md:244,296](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L244) | 省 **~2,800 B**（助力 `pipeline` 稳落 24 KB 内）+ 消 2 处跨文件矛盾 + 去「Harness 深度」黑话 | 低（注意同步改 `feature/references/full-mode-steps.md:165`） |
| **P1-3** | **清理 `requirements` / `system-design` / `dev-tasks` 合并中的术语与空段**：`requirements` 统一把「快速通过意图」改为 `ceremony: fast`（或大白话「免分步确认」）、删固定 `3 题`、删 `L301` 空标题、`L106/L231` 去重；`system-design` 改掉模块 `M1/M2` 缩写（改用模块名，避免撞里程碑 `M-XXX`）、放宽 `I*(§)` 接口前缀硬门与 `code-quality:82` 对齐；并入 `dev-tasks` 时补回漏写的 `move` 档、修正 `archive/04-dev-tasks-archive.md` 路径、删空自检块 | [requirements/SKILL.md:75,112,286,301](file:///Users/mason/Projects/skills/keel-workflow/skills/requirements/SKILL.md#L75)、[system-design/SKILL.md:264,327](file:///Users/mason/Projects/skills/keel-workflow/skills/system-design/SKILL.md#L264)、[dev-tasks/SKILL.md:81-84,106,198-200,211](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-tasks/SKILL.md#L81-L84) | 省 **~1,500 B** + 消 4 处矛盾 + 消 `M1/M2` 碰撞 | 低（`I*` 放宽需同步调 [verify/SKILL.md:121](file:///Users/mason/Projects/skills/keel-workflow/skills/verify/SKILL.md#L121)） |
| **P1-4** | **统一 `feature` 模式命名与清扫 `full-mode-steps.md`**：统一 Lite/Standard/Deep ↔ 轻量/标准/深度命名、补 `summary.details.mode` 的 `deep` 值、删 `>3 目标` 计数阈值、删 `full-mode-steps.md:11,24` 扫描 T 编号的过时指令 | [feature/SKILL.md:68-70,116,318,331](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/SKILL.md#L68-L70)、[full-mode-steps.md:11,24](file:///Users/mason/Projects/skills/keel-workflow/skills/feature/references/full-mode-steps.md#L11) | 省 **~500 B** + 消 1 处工具契约冲突 + 减 3 个同义词 | 极低 |
| **P1-5** | **清理 `bugfix` 维护注记与测试命令矛盾**：删 `L145` 维护备注、统一 `关联功能`/`关联目标` 为「关联目标」、去重 `修复提交` 与 `关联 commit`、修正 `L209` 与 `L177` 冲突的 `--testNamePattern="Bug fix"` | [bugfix/SKILL.md:136,145,177,209,235,259,273](file:///Users/mason/Projects/skills/keel-workflow/skills/bugfix/SKILL.md#L136) | 省 **~400 B** + 消 2 处内部矛盾 | 极低 |
| **P1-6** | **统一 `constraints.md` 本期改动节的表述与纠错**：在新增角色表的同时，顺手将「阶段边界（文档阶段不写代码）」与「frontmatter 三字段」收进角色表/共享层（角色 SKILL.md 删 6+4 处复述）；修 `L169` 粘连行；消掉 `L58,547` 错写 `verify health score`；把一期改到的节里「制品型/行为型 AC」改为大白话（「非编码要求/带档 AC」vs「需测行为 AC」），与 `L225` 自身原则一致 | [constraints.md:58,169,225,416,547](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L58) | 省 **~3,000–4,500 B**（含各角色 SKILL 删复述）+ 消核心自相矛盾 | 中（涉及 `constraints.md` 需 bump `spec_version`；注意与并行开发会话对齐 `parallel/roles`） |
| **P1-7** | **一期范围内 6 个 SKILL.md 统一压缩 `## 语言规则` & `yaml-summary-v1` 信封**：语言规则并入共享约束首条（或一句话），各 SKILL.md 只留 `summary.details` 私有字段表 | 见 §4.2（仅改一期 6 个文件） | 省 **~3,500–4,500 B** | 极低 |

### B. 二期方案（一期范围外：协议大瘦身 + 辅助/规范类收拢与去子指令）

| 编号 | 做什么 | 依据（文件:行） | 预计收益 | 风险 |
|---|---|---|---|---|
| **P2-1** | **`adversarial-review` 瘦身过 24 KB 线 + 消歧**：删 `## 角色`（351 B）、把与 S1~S6 重复的 `## 约束` 压缩为仅留差异项（~2,200 B）、把 Finding 编号 `F-001` 改为 `AR-001`（或 `R-001`）避免撞 keel `F-XXX`、把 `health_score` 改名为「问题权重分 / `issue_score`」（消除与 `sync` 方向相反的同名冲突）、去掉 `--plan/--code/--content`（自然语言或路径判断） | [adversarial-review/SKILL.md:30-46,107,318,371-410](file:///Users/mason/Projects/skills/keel-workflow/skills/adversarial-review/SKILL.md#L30-L46) | 省 **~2,800–3,500 B**（正文降至 ~21.5 KB，**消除仓库最后一个非 dev-workflow 超限警告**）+ 消 2 组高危术语冲突 + 减 3 个 flag | 中（改 `F-001` / `health_score` 需同步改 `references/review-output.schema.json`、`dev-workflow/references/verification-flow.md:446`、模板及自测） |
| **P2-2** | **修 4 个辅助/规范 skill 的已确认硬矛盾**：① `workspace-topology` 表 `L19,194` 删 `inline（缺省）` 改与 `L38-51` 一致；② `testing-guide` `L182` 骨架生成归属改 `dev-workflow`，并裁决 BCA `@covers-branch` / `BCA-XXX` 与禁标注的矛盾；③ `code-self-describe` 删改写「项目根 CLAUDE.md」条款，改由 `agent-memory` 独占；④ `sync` 统一低风险是否免确认、`absorb-mode.md:40-43` 删手改 04 生成区及「有测试文件即 ✅」错误规则 | [workspace-topology/SKILL.md:19,194](file:///Users/mason/Projects/skills/keel-workflow/skills/workspace-topology/SKILL.md#L19)、[testing-guide/SKILL.md:182,230-258](file:///Users/mason/Projects/skills/keel-workflow/skills/testing-guide/SKILL.md#L182)、[code-self-describe/SKILL.md:50,120-122](file:///Users/mason/Projects/skills/keel-workflow/skills/code-self-describe/SKILL.md#L50)、[sync/references/absorb-mode.md:35-43](file:///Users/mason/Projects/skills/keel-workflow/skills/sync/references/absorb-mode.md#L35-L43) | 消 4 处跨 skill 运行时真冲突（防止 agent 撞 K2 门控或写坏根 `CLAUDE.md`） | 低（均为明确规范 bug，零架构风险） |
| **P2-3** | **`shared/constraints.md` 结构性瘦身（61 KB → 目标 ~35–40 KB）**：① 将 40 行历史复盘/设计辩护引文（7.4 KB）迁入 `docs/architecture.md` 或设计稿；② 剥离非运行时规则（Header 说明 + §9 分层记忆 + §11 作用域匹配 + 差异点与跳过项，合计 ~11.4 KB）至 `docs/architecture.md`（审阅规则留给维护者，不占每次运行上下文）；③ 将已封存/废弃的历史注解（`layout.v2`、`skip` 参数族解释、旧 `status-extraction` 废止史）清出活正文 | [constraints.md:1-37,188,342-358,381-402,453-455,480,498-508,535-548](file:///Users/mason/Projects/skills/keel-workflow/skills/shared/constraints.md#L1-L37) | 省 **~18,000–22,000 B**（每次引用协议层的全链路 token 成本直降 ~30–35%）+ 减少 `doc/two-kinds`/`[现状]`/`[新增]`/`[废弃]` 标签噪音 | 中（须保证被外部引用的 `rule_id` 锚点不失效，需跑全仓死链扫描与 `health-lint`） |
| **P2-4** | **辅助类 Skill 收拢（30 → 22~24，视用户取舍）**：<br>① `insights` 并入 `requirements`（`references/external-insights.md`）：消除绕过 BA 直写 01/02 的双轨，删遗留模板矛盾；<br>② `ui-orchestrator` 降级为 `shared` 或 `system-design`/`dev-workflow` 的 20 行 reference；<br>③ `commit-convention` + `git-safety` 合并为一个内部规范或并入 `code-quality` reference；<br>④ `compound` 并入 `sync` 作为收尾沉淀步骤（或保留独立）；<br>⑤ `codebase-insight` 并入 `retrofit`（供 `onboard`/设计按需调用），评估 `onboard` 是否并入 `sync` | 见 §2.2 各 skill 依据与 [insights/SKILL.md:151-200,272,388-399](file:///Users/mason/Projects/skills/keel-workflow/skills/insights/SKILL.md#L151-L200)、[ui-orchestrator/SKILL.md:16-24](file:///Users/mason/Projects/skills/keel-workflow/skills/ui-orchestrator/SKILL.md#L16-L24)、[codebase-insight/SKILL.md:31,111](file:///Users/mason/Projects/skills/keel-workflow/skills/codebase-insight/SKILL.md#L31) | 减少 **4–7 个独立 skill**，SKILL.md 总量再省 **~25,000–40,000 B**，消除 `schema_version` 独立版本体系与 `insights` 绕道写 01/02 漏洞 | 中–高（需全仓改引用、改 `pipeline` `close`/`insights` 入口、`devdocs-layout.md` owner 列及 `README.md`/`docs/workflows.md`；按 `AGENTS.md:13` 跨 skill 协议改动需先出二期设计稿） |
| **P2-5** | **辅助类消除用户面子指令 & `refactor` 去重**：<br>① `backlog`（6 flag）、`agent-memory`（3 flag）、`code-self-describe`（4 flag）、`onboard`（2 flag）、`compound`（2 flag）、`board`（1 flag）、`sync`（`--archive` 改自然语言触发）、`pipeline realign`（精简 health 专属 6 个 flag 到 reference/内部）均改自然语言 + 项目态驱动；<br>② `refactor` 清掉 `testing-guide:54` 登记的 7 处 80% 镜像与 `code-quality` MTE 重复表；<br>③ 全仓其余 17 个 SKILL.md 统一清重复「语言规则」与完整 `yaml-summary-v1` 信封；清孤立 `skills/dev-workflow/CLAUDE.md` | [backlog/SKILL.md:39-44](file:///Users/mason/Projects/skills/keel-workflow/skills/backlog/SKILL.md#L39-L44)、[agent-memory/SKILL.md:34-35,125](file:///Users/mason/Projects/skills/keel-workflow/skills/agent-memory/SKILL.md#L34-L35)、[onboard/SKILL.md:29-30,394-405](file:///Users/mason/Projects/skills/keel-workflow/skills/onboard/SKILL.md#L29-L30)、[refactor/SKILL.md:33,216-282](file:///Users/mason/Projects/skills/keel-workflow/skills/refactor/SKILL.md#L33)、[dev-workflow/CLAUDE.md](file:///Users/mason/Projects/skills/keel-workflow/skills/dev-workflow/CLAUDE.md) | 减少 **~20+ 个用户面 flag** + 省 **~6,000–9,000 B** + 消 `refactor` 阈值镜像债 | 低–中（需同步核对 `health-lint.py` `flag/dangling-reference` 检查与自测夹具） |

---

## 六、推荐顺序

> 排序逻辑：**先顺手（一期零额外切换成本）→ 再修硬病与超限（零架构争议、高确定收益）→ 再削全局底座（最高 token 杠杆）→ 最后做辅助类合并与去 flag（影响面广、需一期实测数据佐证）**。供用户拍板：

1. **随一期顺手完成（P1-1 ~ P1-7）**：一期已打开这 6 个角色/编排文件与 `constraints.md`，合并顺带清完硬错、空段、术语撞车与重复表，不扩一期范围、不与开发流程/并行会话新起冲突，立刻省 ~9–12 KB 并稳过 24 KB 线。
2. **二期第 1 步：修 4 处跨 skill 硬矛盾 + `adversarial-review` 压到 24 KB 内（P2-2 → P2-1）**：均为明确规范 bug / 超限告警，无需等实测即可独立小 PR 落地（`adversarial-review` 若暂不改 `health_score`/`F-001` 协议字段，仅删重复约束与 `## 角色` 即可先降到 22 KB 内过线）。
3. **二期第 2 步：`shared/constraints.md` 瘦身（P2-3）**：单文件 61 KB 是全库最大公因子，把历史辩护与设计哲学迁入 `docs/architecture.md`，收益辐射全部 30 个 skill 且不改变任何 skill 边界。
4. **二期第 3 步：辅助类小 skill 合并/降级（P2-4）**：按一期设计稿 §10 原则，待一期与开发流程会话合入并跑过实测后，优先处理争议最小的三项（`ui-orchestrator` 降级、`commit-convention + git-safety` 合并、`insights` 并入 `requirements`），再由用户决定 `compound` / `codebase-insight` / `onboard` / `code-self-describe` 的去留。
5. **二期第 4 步：辅助类去用户面子指令与全仓去重收尾（P2-5）**：在辅助类最终清单定型后统一收口剩余 flag、`refactor` 80% 镜像和 23 处重复样板，避免先改后删返工。

---

## 七、未核实项

以下内容本次调研**未逐行完整阅读或未运行验证**，特此标注边界（不混作已核实事实）：

1. **次级 `references/` 与 `templates/` 正文**：本次通读了全部 30 个 `SKILL.md`、`shared/constraints.md`、`shared/devdocs-layout.md`、`AGENTS.md`、一期设计稿及 7 份高风险 reference/template（`health-scoring.md`、`absorb-mode.md`、`archive.md` 前 90 行、`realign.md` 前 90 行、`realign-scope-health.md` 前 60 行、`full-mode-steps.md`、`p-severity-rubric.md`、`verify-report.md`、`devdocs-state-template.md`、`dev-workflow/CLAUDE.md`），对其余约 60 份 `references/` 与 `templates/` 仅做了字节统计与关键词脚本扫描。因此，次级 reference 内部可能还有未检出的局部矛盾或过期 flag。
2. **运行时脚本与适配器硬编码依赖**：未完整逐行审查 `skills/pipeline/scripts/health-lint.py`、`skills/shared/scripts/keellib/*.py` 与 `adapters/*` 对特定 skill 名（如 `insights`、`codebase-insight`、`ui-orchestrator`）或特定 flag 名的硬编码引用；执行 P2-1 / P2-3 / P2-4 / P2-5 前须先 grep 校验 `scripts/`、`adapters/` 和测试用例。
3. **`dev-workflow` 与 `dev-flow` 内部细节**：按任务分工归另一会话，仅统计其体积与 SKILL.md 表层口径，未展开审查其 9 份（128 KB）`references/` 内部的重复与矛盾。
4. **实际 token 节省量**：方案中的字节省量为基于当前文件实测字节的静态估算，未在真实会话中跑多轮 E2E 测算按需加载后的实际上下文 token 降幅；且 `skills/pipeline/scripts/__pycache__/health-lint.cpython-314.pyc`（79 KB）是否为 `.gitignore` 覆盖或本地运行遗留未进一步核实。