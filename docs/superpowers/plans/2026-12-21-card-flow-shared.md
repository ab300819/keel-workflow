# 共用单卡流程 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把单卡做法抽成 `skills/shared/card-flow.md`，dev-workflow 与 dev-flow 都链接它；dev-flow 改为每项本地提交、契约一次批完、整份输入集中审查、git 查冻结。

**Architecture:** 纯规格改动（Markdown）。card-flow.md 用中性措辞写 7 步与四个插槽；两个 SKILL.md 只填插槽取值和各自独有的规则。dev-workflow 行为不变。

**Tech Stack:** Markdown skill 规格；校验用 health-lint、`git diff --check`、锚点检查脚本、`rg`。

**Spec:** `docs/superpowers/specs/2026-12-21-card-flow-shared-design.md`

## Global Constraints

- 工作区：`/Users/mason/.paseo/worktrees/1hpcbw3p/dev-flow-opt`，分支 `refactor/dev-flow-opt`；⛔ 不改主仓库，⛔ 不升 plugin.json 版本，⛔ 不 push、不合并 main。
- SKILL.md ≤ 500 行、正文 ≤ 24000 字节。
- card-flow.md 不出现 keel 概念：台账、`task commit`、`01`/`03`、`audit/<id>/`、`T-XX`、`.keel/bin/keel`。
- 一条规则只写一处：card-flow.md 写过的条目，两个 SKILL.md 不复述。
- 外审异种模型选择以 adversarial-review 为唯一真源，dev-flow 只链接。
- dev-workflow 不升 `devflow.v7`，constraints.md 不升 `spec_version`。
- 提交用 Conventional Commits，中文，结尾 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。
- 文档用中文。

## Review Focus

1. dev-workflow 读者只看 SKILL.md + card-flow.md 能否完整做一张卡：插槽取值齐全，「无可测行为」判定条件、依赖与升档、断点续做的台账依据都还在。
2. dev-flow 单 issue（无计划文档）路径：没有勾选可依赖，断点续做落回 card-flow 的 git 判定；起点 sha 文件不存在时（首次）怎么写入。
3. dev-flow 多项计划：契约一次批完后，中途某项被「怀疑测试有错」停下，其余项与集中审查怎么接续。
4. dev-flow 风险标记触发外审时，adversarial-review 的调用形态（非 embedded-headless，不落 keel L2）有没有可执行的入口。
5. 所有原指向 `dev-workflow/SKILL.md#做一张卡` 第 2 步（表征测试判定）的链接，改到 card-flow 后锚点有效。

---

### Task 1: 抽出 card-flow.md，dev-workflow 改为链接

**Files:**
- Create: `skills/shared/card-flow.md`
- Modify: `skills/dev-workflow/SKILL.md`（§做一张卡 59–75 行、§停点 提交行）
- Modify: `skills/dev-workflow/CLAUDE.md:9`
- Modify: `skills/refactor/references/rewrite-flow.md:61`、`docs/workflows.md:332`（「第 2 步」链接改到 card-flow）

**Interfaces:**
- Produces: `skills/shared/card-flow.md` 的稳定锚点。Task 2、3 链接这些锚点：
  - `## 插槽`（宿主必须定义：验收依据、提交登记、注错记录与免测理由落点、冻结检查）
  - `## 步骤`（1–7 编号固定）
  - `## 无可测行为的卡`
  - `## 断点续做`
  - `## 提交条件`
  - `## 子代理用途`

- [ ] **Step 1: 写 card-flow.md**
  - 内容取自 dev-workflow SKILL.md 59–75 行，改为中性措辞。
  - 加 `## 插槽`，说明宿主各自定义哪四项。
  - 加 `## 提交条件`：Commit T 新测试按预期失败且无基线外新失败；Commit 1 测试全过。
  - 冻结写成原则，具体检查方式由插槽决定：「Commit T 之后到本卡 Commit 1 之间，本卡 Commit T 的测试文件不得改」。
  - 表征测试与纯搬移全绿的判定留在第 2 步。
  - 写代码、测试、UI 规范的协作 skill 链接（`/code-quality`、`/testing-guide`）随之移入。
- [ ] **Step 2: 改 dev-workflow §做一张卡**
  - 一句话骨架，链接 `../shared/card-flow.md`。
  - 一张插槽取值表：
    - 验收依据 = 01 AC + 03 用例；轻量入口用简短契约。
    - 登记 = `task commit`（Commit T 加 `--kind test`）。
    - 注错记录 = `audit/<id>/` + `--record`；免测理由 = `--test-exempt-reason`。
    - 冻结 = 完成门。
  - 保留独有规则：
    - 失效卡链接。
    - 依赖状态（待开发 / 进行中 / review_pending）与只升不降的升档。
    - 「无可测行为」的判定条件（`⚪ 不适用`、制品型 AC）。
    - 断点续做以台账登记为第二依据。
    - 复用已冻结测试集时登记原测试提交、不重复注错。
    - `mode` 非 inline 时拆仓。
    - 骨架示例链接 skeleton-examples.md。
    - UI 链接 ui-quality-checklist。
  - 停点表「提交」行的条件改为链接 card-flow `#提交条件`。
- [ ] **Step 3: 改链接**
  - rewrite-flow.md:61 与 workflows.md:332 的「做一张卡第 2 步」改指 card-flow `#步骤`。
  - CLAUDE.md:9 改为「做卡流程在 shared/card-flow.md，SKILL.md 只写插槽取值」。
- [ ] **Step 4: 校验**

Run（worktree 根）:
```bash
git diff --check
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills | tail -1
rg -n "台账|task commit|audit/<id>|T-XX|\.keel/bin|01 |03 " skills/shared/card-flow.md
wc -c skills/dev-workflow/SKILL.md
```
Expected:
- diff --check 无输出。
- health-lint 输出 `blocker=0 warning=1`。
- rg 无命中。
- SKILL.md 字节数不超过 Task 前的 15942 + 600（插槽表抵消搬出的文字）。

再跑锚点检查（见 Task 3 Step 3 的脚本），Expected：bad 10（全是分支前已有的）。

- [ ] **Step 5: Commit**
```bash
git add skills/shared/card-flow.md skills/dev-workflow skills/refactor/references/rewrite-flow.md docs/workflows.md
git commit -m "refactor(shared): 抽出共用单卡流程 card-flow.md，dev-workflow 改为填插槽"
```

### Task 2: dev-flow 改用 card-flow 与集中审查

**Files:**
- Modify: `skills/dev-flow/SKILL.md`（整体改写受影响各节）

**Interfaces:**
- Consumes: Task 1 的 card-flow 锚点。
- Consumes: adversarial-review 的外审选择规则 `skills/adversarial-review/references/external-reviewer-integration.md#embedded-headless-模式dev-workflow-组审查`，只取「选择规则」，不落 L2。

- [ ] **Step 1: 改写 dev-flow SKILL.md**
  - 五阶段表改为：
    1. 输入定位。
    2. 执行契约：多项时一次批完。
    3. 逐项做卡：按 card-flow。
    4. 集中审查。
    5. 交付。
  - 三硬门控改为三道门：Contract Gate、单卡流程、集中审查。
    - Gate 1 增加「多项计划开工前为所有项各写契约、一次 AskUserQuestion 批完」。
    - 删 Gate 2 正文与 Gate 3a 中被 card-flow 覆盖的条目。
  - 插槽取值表：
    - 验收依据 = 契约 `expected_behavior`。
    - 登记：sha 记进交付报告。
    - 注错记录写进交付报告；免测理由 = 契约 `evidence_plan` 的降级原因。
    - 冻结 = `git diff <Commit T> <Commit 1> -- <本项 Commit T 的测试文件>`，输出为空；命令与输出贴进交付报告。
  - 集中审查：
    - 时机：整份输入全部提交后做一次。
    - 材料：`git log -p <起点>..HEAD`。
    - 新上下文子代理校验 diff ↔ 各项契约 ↔ 证据，含核对每项冻结输出。
    - `risk_flags` 含 `auth/data-loss/schema/public-api` 或 `--audit` 时，追加一次异种模型外审（选择规则链接 adversarial-review），结论写进交付报告。
    - Blocker 修复后复审；第二轮仍有 Blocker 则停下交用户。
    - 契约外发现进 deferred。
  - 删：
    - 「执行模型」节。
    - `--strict-tdd`、`--no-commit` 两个 flag。
    - 批量模式「每项独立走完三门控，不做批末统一审查」。
  - 提交规范：每项都本地提交 Commit T 与 Commit 1，绝不推送；Verify 未过不提交的旧句删掉。
  - 断点续做：
    - 有计划文档时以勾选为准，每项 Commit 1 后勾选，审查未过不撤勾。
    - 单任务输入按 card-flow 的 git 判定。
    - 起点 sha 在开工时写入 `$(git rev-parse --git-path dev-flow/start)`；该文件已存在则沿用，审查通过并交付后删除。
  - 交付报告 Verify 段改为：每项冻结检查输出与注错记录，加一行集中审查结论（外审方及其模型，如有）。
  - 约束清单同步：删「Fresh-Context Review 必须……」的逐项含义，改为集中审查由新上下文子代理做。
- [ ] **Step 2: 校验**

Run:
```bash
git diff --check
rg -n "strict-tdd|no-commit|Test Agent|Impl Agent|Test Pass|Impl Pass|不做批末统一审查" skills/dev-flow/SKILL.md
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills | tail -1
wc -c skills/dev-flow/SKILL.md
```
Expected:
- diff --check 无输出。
- rg 无命中。
- health-lint 输出 `blocker=0 warning=1`。
- SKILL.md 字节数小于 24000。

- [ ] **Step 3: Commit**
```bash
git add skills/dev-flow/SKILL.md
git commit -m "refactor(dev-flow): 改用共用单卡流程，每项本地提交、契约一次批完、整份输入集中审查"
```

### Task 3: 连带文字与走查

**Files:**
- Modify: `README.md:90`、`:104`、`:130`
- Modify: `docs/workflows.md:374`
- Modify: `docs/architecture.md`（追加一条决策记录，格式照该文件已有条目）

- [ ] **Step 1: 改连带文字**
  - README:90 的「三道质量门控」、:104 的「契约 → 红绿 → 验证」、:130 的「fresh-context 审查」，改为「契约 → 单卡流程 → 集中审查」。
  - workflows.md:374 同步改。
  - architecture.md 记一条：单卡流程抽到 shared/card-flow.md，两个 skill 填插槽。
- [ ] **Step 2: 代表性走查（读文字，不改代码）**
  - 按 dev-flow 文字走三个场景：
    - 单 issue：契约 → T → 1 → 审查 → 报告。
    - 三项计划，第 2 项中途「怀疑测试有错」停下后续做。
    - 带 `risk_flags: [auth]`。
  - 按 dev-workflow 文字走一张行为卡。
  - 每个场景记下：入口、每步读到哪段文字、停点、产物。有走不通的地方，改对应的 SKILL.md 或 card-flow.md 并记下。
  - 结果写进 `docs/superpowers/specs/2026-12-21-card-flow-shared-walkthrough.md`。
- [ ] **Step 3: 全量校验**

Run:
```bash
git diff --check main...HEAD
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills | tail -1
python3 <workspace>/anchors.py skills   # 锚点检查脚本，executor 在工作区重建（遍历 md 链接，按 GitHub slug 规则核对 #锚点）
rg -n "dev-workflow/SKILL.md#做一张卡" skills docs | rg "第 2 步"
```
Expected:
- diff --check 无输出。
- health-lint 输出 `blocker=0 warning=1`。
- 锚点检查 bad 10，与分支前相同。
- 最后一条 rg 无命中。

- [ ] **Step 4: Commit**
```bash
git add README.md docs/workflows.md docs/architecture.md docs/superpowers/specs/2026-12-21-card-flow-shared-walkthrough.md
git commit -m "docs: 共用单卡流程连带说明与走查记录"
```
