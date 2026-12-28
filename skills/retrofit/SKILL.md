---
name: retrofit
description: 为已有项目建立 keel 基线、迁移旧版 keel 文档，或只读盘点代码库的边界、模块、接口与技术约束（生成盘点报告，不改代码）。了解项目上下文用 agent-memory。
allowed-tools: Read, Write, Edit, Glob, Grep, AskUserQuestion, Bash, Task
metadata:
  patterns: [inversion, generator]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 项目改造

将已有工程改造为 keel 流程，或将旧版 keel 迁移到新规范。

接受中英文提问，中文回复，文档用中文。

## 快速开始

**一句话**: 将已有项目适配 keel 工作流，或将旧版 keel 迁移到新规范。

**最常见用法**: `/retrofit`（自动检测项目状态）

**规范升级回扫**：只接 pipeline 规范回扫的握手 task「回扫基线」，00-baseline.md 按当前版本查漏补缺（⛔ 只补结构，不改带来源标注的正文），见 [references/realign.md](references/realign.md)

**只读盘点**：只要分析代码库、生成 `docs/codebase-insight.md` 时，按[只读盘点代码](references/codebase-insight.md)执行，不建基线。

**不适合?** 新项目→pipeline 的初始化流程，已有项目加功能→请 `/pipeline` 追加功能

## 触发条件

- 用户希望将现有项目适配 keel 流程
- 用户需要标准化项目文档
- 用户要迁移或升级已有 keel 文档
- 项目缺少文档，需要建立可维护的基线
- 只想盘点代码库的系统边界、模块、接口和技术约束

## 与 realign 的边界

retrofit 与 realign（规范升级回扫）**互补不重叠**，**以 frontmatter + `spec_version` 字段为主判据**：文档顶部 YAML frontmatter 存在且含有效 `spec_version` → 信任元数据，归 **realign**（pipeline 的规范回扫）；反之（无 frontmatter / 无 `spec_version` / 无 keel）归 **retrofit**。详见 [../pipeline/references/realign.md](../pipeline/references/realign.md) § 与 retrofit 的边界。

## 工作流程

```text
1. 扫描项目结构
   │
   ▼
2. 检测项目状态
   │
   ├── 无 docs/devdocs/ ──────────────────► 建立项目基线
   │
   ├── 已接入、基线已建 ───────────────────► 无需改造
   │
   ├── 有 keel（符合规范）────────────► 无需改造
   │
   └── 有 keel（旧版）────────────────► 版本迁移
   │
   ▼
3. 呈现方案 + AskUserQuestion 确认
   │
   ▼
4. 执行
   │
   ├── 建立基线：调查 → 校验 → 推导 → 提问 → 落盘（项目配置、00-baseline.md、护栏）
   └── 版本迁移：出草稿 → 补齐 → 确认 → 写入
   │
   ▼
5. 收尾
   │
   ├── 基线路径：不产报告（建立记录已在基线内）
   └── 版本迁移：生成 00-retrofit-report.md
```

---

## 方案确认规范

扫描项目结构和检测状态后，**展示改造策略并使用 AskUserQuestion 让用户选择执行分支**，确认后再生成/更新文档。

### 版本迁移场景

说明会迁什么、删什么、分两步合入，让用户选择：

> 检测到旧版 keel，建议迁移：
> 1. **迁移**（推荐）- 先出草稿和报告，补齐后再给你确认一次才写入
> 2. **先接入、后迁移** - 旧文档挪到 `docs/legacy/`，新需求马上受检查，旧内容以后按需搬；搬之前旧决策不受检查
> 3. **只出草稿和报告** - 不改 `docs/devdocs/`
> 请选择。

### 建立基线场景

展示调查覆盖面和校验结果后，让用户选择：

> 调查与校验结果如下，请确认或调整：
> 1. **确认调查结果**，开始建立基线
> 2. **补充材料**（指定被漏掉的文档 / issue / 历史资料）后再调查
> 3. **调整基线范围**（哪些节先建、哪些标未知）

### 方案必须包含

**建立基线**：调查覆盖面（已挖的材料来源）→ 校验结果（已佐证 / 未可验 / 与代码矛盾 各几条）→ 待提问项清单 → 预估「未知」比例 → 风险与注意

**版本迁移**：各类条目抽出多少 → 要人判断的 → 会删除、改写的文件 → 哪些需求没做完

### 约束
- **符合当前规范的项目**：直接告知用户无需改造并退出，不进入分支选择
- 用户选择前：只展示方案，不写入任何文件
- 用户选择后：按分支生成 `docs/devdocs/` 下的文档
- **基线草案**：落盘前必须展示带来源标注的草案供用户确认；用户未表态的条目保持 `推导待确认`，不得升格

## 项目状态检测

### 检测逻辑

```text
0. 握手 task 指明回扫基线？
   │
   ├── 是 → 直接进 realign 子流程（见 references/realign.md），跳过下方全部检测
   │        ⛔ 只补结构（缺失章节 / frontmatter 字段），不改带来源标注的正文
   │
   └── 否 → 继续
   │
   ▼
1. docs/devdocs/ 是否存在？
   │
   ├── 不存在 → 建立项目基线
   │
   └── 存在 → 有 records/meta.json？
       │
       ├── 有 → 已接入，逐项看，都没有才是无需改造（提示下一步 `/pipeline` 加功能）：
       │        · 有基线，而 adoption 缺某个代码仓，基线的「本基线的局限」也没写该仓「代码范围未核实」
       │          → 取建立基线时该仓所在的提交，补跑 `init --adoption`；定不下来就不登记，把这句写进局限
       │        · 基线是 baseline.v1（没有章节标记）→ 按 references/realign.md 的 v1 → v2 补齐
       │        · 没有基线，而项目在接入 keel 之前就有代码 → 问用户要不要建立项目基线
       │
       └── 没有 → 有 01~04 或旧的 state/？
           │
           ├── 有 → 版本迁移流程；新项目只是先写了这些文件的，照命令的提示处理
           │
           ├── 没有，但有旧的 backlog.md 或 05-bugfix-log.md → 先走版本迁移流程，
           │        把里面的条目迁成记录；有旧基线的再按下一条补齐
           │
           └── 只有 00-baseline.md → 旧基线，按 references/realign.md 的 v1 → v2 补齐
```

⛔ 只有基线、没有 01~04 是正常状态，不是「旧版待迁移」：还没有需求，自然没有编号。当成缺编号去迁移，会把刚建好的基线迁回旧形态。

---

## 版本迁移流程（旧版 keel）

完整步骤、补草稿的规则和各类旧文件的去向见 [references/version-migration.md](references/version-migration.md)。

要点：
- 工具抽取成草稿（`keel migrate --draft`），模型照原文补齐，用户确认后整份校验写入（`keel migrate --apply`）
- 先在短分支上迁项目级内容、补齐基线、合入主分支；再开需求分支迁没做完的需求。⛔ 次序不能反
- 抽不出、拿不准的看迁移报告，问用户，⛔ 不猜
- 用户选先接入的，走[先接入、后迁移](references/version-migration.md#先接入后迁移)

---

## 建立项目基线（无 keel）

当项目没有 keel 文档时执行。完整流程（调查范围 / 校验规则 / 来源标注 / 提问纪律 / 落盘）见 [references/new-project-retrofit.md](references/new-project-retrofit.md)，各章写法见 [templates/baseline-template.md](templates/baseline-template.md)。

**基线只记录重扫代码无法重建的信息。** 模块 / 接口 / 数据对象 / 技术栈归 `docs/codebase-insight.md`；当前进度 / 待办归任务台账（`.keel/bin/keel next`）。

要点：

- Step 1 调查：先弄清代码在哪几个目录（已有 `workspace:` 声明的照它，没有就问用户），再按[只读盘点代码](references/codebase-insight.md)摸排 + README / CHANGELOG / git 提交信息 / issue·PR / 实跑构建测试；环境若提供跨会话历史检索（如 `/mem-search`），一并取「当初为什么这么定」，⛔ 其结论同样走 Step 2 校验与来源标注，不因来自记忆库而免检
- Step 2 校验：拿代码检验文档里每条可验证陈述 → `已佐证` / `未可验` / `与代码矛盾`
- Step 3 推导：起草带依据标注的草案，每条写清「据什么」
- Step 4 提问：只问推不出、依据薄弱、或校验出矛盾的项；⛔ 每题必须有「我也不清楚」出口
- Step 5 落盘：先落工作区拓扑声明，再初始化并[登记接管提交](references/new-project-retrofit.md#step-5-落盘)，然后写 `docs/devdocs/00-baseline.md`、把护栏登记成决策；不产 `01`~`04`

**存量代码不编号。** 首次通过 `/pipeline` 添加功能时才建 `01-requirements.md`，编号从新需求起。
改造完成到首个需求之间，`/board`、`/verify`（用例设计）会拒绝运行——**这是正确行为**，还没有需求，当然不能评审需求。

---

## 改造报告

**仅版本迁移路径生成** `00-retrofit-report.md`：`.keel/bin/keel doc new retrofit-report` 建骨架（在 `migrate --apply` 之后），按章节提示填，编号映射表从 `.keel/migration-report.md` 原样搬来。编号只来自旧文档里已有的内容，⛔ 不从代码推导。「下一步」按现状选：检查追溯用 `/sync`，补需求用 `/requirements`，接着开发或加功能用 `/pipeline`。

**基线路径不产报告**：待完善的写进基线「建立记录」的局限清单。它跟着基线走，下次读基线的人才看得到这份基线的局限。

**关键规则**：基线不是终点。有新需求 → `/pipeline` 加功能；补充项目背景或把 `推导待确认` 升为 `用户确认` → `/requirements`（背景信息），写入 `00-baseline.md`。

**工作区拓扑**：两条路径都在第一次登记代码仓之前做，位置见各自的步骤，这里不重复。

**记忆同步(成功路径必做)**:改造成功、`docs/devdocs/` 生成后,委托 `/agent-memory`（握手 task 写「更新」）同步 AGENTS.md(keel 项目会包含工作流路由节),基线 §2.1 的发布状态**来源为「用户确认」时**,在握手 `inputs.release_status`(`unreleased` / `released`)里带上,由它写进「约定」节;来源是已有文档、推导待确认或未知时 ⛔ 不传(传了会被当成用户当面确认,等于把待确认升格)。写 AGENTS.md 走 agent-memory 的窄例外(见下方约束「Write 工具仅用于写入 docs/devdocs/」),本 Skill 不直接 Write 该文件。失败语义:ℹ️ 不阻塞改造交付,blockers 记入报告。

---

## Skill 协作

| 场景 | 协作 Skill | 说明 |
|------|-----------|------|
| 基线增量补全 | `/requirements`（背景信息） | 把 `未知` / `推导待确认` 升为 `用户确认` |
| 需求审查 | `/requirements` | 审查需求文档（须先有 `01`，首次通过 `/pipeline` 添加功能时创建） |
| 设计审查 | `/system-design`（设计） | 审查系统设计（同上，须先有需求文档） |
| 测试用例 | `/verify`（用例设计） | 完善测试用例设计（同上，须先有需求文档） |

---

## 约束

### 阶段边界约束（最高优先级）
- [ ] **⛔ 禁止继续：文档阶段不得产出实现代码**（恢复方式：使用 /dev-workflow 执行编码）
- [ ] Write 工具仅用于写入 `docs/devdocs/` 下的 Markdown 文档和只读盘点的 `docs/codebase-insight.md`;窄例外:改造成功后委托 `agent-memory` 写其受管记忆文件(`AGENTS.md`/`CLAUDE.md` 导入行),其余业务文件仍禁止

### 方案确认约束

- [ ] **扫描项目 + 检测状态后，必须展示方案并等待用户选择执行分支**
- [ ] **方案必须包含改造策略和调查覆盖面与预估未知比例（建立基线）或迁移动作清单（版本迁移）**

### 检测约束

- [ ] **必须先检测项目状态（无 keel / 已接入 / 旧版）**
- [ ] 必须扫描常见文档目录

### 迁移约束

- [ ] **`--apply` 前必须用户确认草稿和要删除的文件**
- [ ] 编号、删除和改写只由 `keel migrate` 做

### 基线内容约束

- [ ] **⛔ `00-baseline.md` 不得出现模块表 / 接口表 / 数据对象表 / 依赖图 / 技术栈清单 / 目录结构树**（→ `codebase-insight.md`）
- [ ] **⛔ 不得出现当前分支 / 未提交改动 / 完成率 / 待办**（分支与未提交改动看 git；完成率与待办 → `.keel/bin/keel next`）
- [ ] **⛔ 不得从实现细节推导出「必须保持此行为」**——最大的危害不是过时，是把实现偶然性写成设计意图
- [ ] **⛔ 不得出现没有来源标注的断言**；推不出就标 `未知`
- [ ] **⛔ `推导待确认` 不得因用户沉默而升格为 `用户确认`**
- [ ] **⛔ 每次提问必须提供「我也不清楚」出口**，且选它不算失败——不给出口，用户被迫瞎选产生的假信息比标 `未知` 更糟
- [ ] 护栏登记成决策，写不出「约束哪些改动」的不登记；`推导待确认` 的只写 `提议`
- [ ] 「已知未知」每条必须写出「确认前的安全默认动作」

### 输出约束

- [ ] 基线路径只产 `00-baseline.md` 和 `records/`，不产 `01`~`04`

---

## 错误处理

详见 [references/error-handling.md](references/error-handling.md)（调查材料不足、项目无任何文档）

---

## 子 Agent 摘要格式

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回。`output_files` 为 `docs/devdocs/00-baseline.md`；下一步通常是 pipeline 功能流程。`summary.details` 私有字段：

```yaml
path: baseline | version-migration
baseline_established: true
adoption: { app: "a1b2c3d" }   # 仓名 → 接管提交
counts:
  用户确认: X
  已有文档: X
  推导待确认: X
  未知: X
evidence_conflicts: X
build: "pass | fail | none"
tests: "pass | fail | none"
```

## 输出文件

**基线路径**：

```text
docs/devdocs/
├── 00-baseline.md          # 项目基线
└── records/                # 项目配置（含接管提交）与登记成决策的护栏
```

附带：`docs/codebase-insight.md`（用户确认草案后与基线一起写）；`AGENTS.md` 的领域术语与架构决策节（委托 `agent-memory` 写）。

**版本迁移路径**：

```text
docs/devdocs/
├── 00-retrofit-report.md   # 迁移报告，含编号映射
├── 00-baseline.md          # 补齐到当前版本
├── records/                # 项目配置、缺陷、决策、暂缓项
└── state/、01~03           # 只在需求分支上：没做完的需求
```
