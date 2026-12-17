# 角色梳理与主链路收拢（一期）实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把主链路收成 BA / 架构师 / 开发 / QA 四个角色 skill（dev-tasks 并入 system-design，test-cases、test-run 并入 verify），收口台账状态写权，去掉用户面子指令，并简化一期范围内的表述。

**Architecture:** 纯规格改动（Markdown）加少量提示文案。合并后的 SKILL.md 只留职责、阶段判断、确认点与证据，阶段细则放 `references/`，按阶段读入。分工与台账写权的真源写进 `skills/shared/constraints.md`，各 skill 只链接。

**Tech Stack:** Markdown 规格；验证用 `rg`、`wc`、`git`、`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`、仓库已有的检查脚本。

**Spec:** `docs/superpowers/specs/2026-12-17-roles-consolidation-design.md`（下称「设计稿」，执行者必须通读）

## Global Constraints

- 先读仓库根 `AGENTS.md`，按其修改约束工作；中文写作。
- SKILL.md ≤ 500 行、正文 ≤ 24 000 字节（health-lint `skill/size-cap`）。
- ⛔ 不改 `.claude-plugin/plugin.json`、根 `plugin.json` 的 `version`。
- ⛔ 不改 `skills/dev-workflow/**`、`skills/dev-flow/**`（设计稿 §7，需协调）。
- ⛔ 不改 devdocs 文件名与协议值：`01-requirements.md` ~ `05-*.md`、`04-dev-tasks.md`、`verify-report.md`、`readiness-report.md`、`source` 默认值 `"dev-tasks"`、`devdocs_id`。
- ⛔ 不改 `docs/audits/**`、已有设计稿（历史记录）。
- 移动文件用 `git mv`，删除用 `git rm`（git-safety skill）。
- 一条规则只写一处：改规则前 `rg` 它的复述，收回真源后删副本。
- 合并时删掉的规则，删除依据写进该任务的提交说明；删不动、又压不进上限的规则，列出来停下问用户，⛔ 不自行裁。
- 被吸收 skill 之间的矛盾：以现行工具行为（keel CLI、health-lint、donegate）为准；工具不覆盖的列出来问用户。
- 提交信息用 Conventional Commits，结尾加 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。
- 附录文件：`docs/superpowers/specs/2026-12-17-roles-consolidation-appendix.md`（Task 0 创建，后续任务追加）。

## Review Focus

1. **单阶段调用变重**：只调 verify 设计用例、只调 system-design 拆任务时，读入量不得超过合并前（设计稿 §8.2a）。各合并任务的最后一步按冻结基线复测。
2. **台账状态写入丢失**：dev-workflow 被 pipeline 用 Task 委托时，它中途调 verify 清审后，上游任务仍能从 `review_pending` 转为 `已完成`（设计稿 §5a ②）。Task 1 的规则文字和 Task 3 里 verify 的清审段都要覆盖这条路径，Task 8 的推演要走到它。
3. **去掉 flag 后阶段选错**：用户只说「帮我检查一下」时，verify 必须报出所选阶段和依据，拿不准就问（`confirm/route-proposal`），不能静默选一个。Task 3 的阶段判断表要写依据列。
4. **编号引用断链**：01→02→03→04→readiness-report 中，04 的任务引用了 03 尚未定义的测试编号。Task 2 拆任务阶段的前置条件要写「03 已有对应用例」，Task 8 的推演核对闭合。
5. **旧入口静默失效**：用户照旧输入 `/keel:dev-tasks` 或 `/verify --readiness`。前者不留空壳（用户定），README 和 docs/workflows.md 写明去向；后者 verify 要能把 `--readiness` 当自然语言理解，不报错。Task 7 改 README，Task 3 的阶段判断写「用户原话含旧参数名时按同义词理解」。

---

### Task 0: 冻结基线

**Files:**
- Create: `docs/superpowers/specs/2026-12-17-roles-consolidation-appendix.md`

**Interfaces:**
- Produces: 附录 A（基线）。后续任务按 A.1 的阶段清单复测，Task 8 按 A.2 ~ A.4 对比。

- [ ] **Step 1: A.1 单阶段读入清单（合并前）**。为下列阶段列出合并前会读入的文件和字节数，每个文件写一句「为何必读」的依据（SKILL.md 里的哪句话要求读）：设计（system-design）、拆任务（dev-tasks）、用例设计（test-cases）、运行测试（test-run）、文档对齐（verify --docs）、实现验收（verify --impl）、UI 对齐（verify --ui）、开发就绪（verify --readiness）、清审（verify --review-drain）、需求（requirements 初始模式）。字节用 `wc -c <文件…>`。
- [ ] **Step 2: A.2 场景读入清单（合并前）**。按设计稿 §8.6 的三个请求（新项目 init、已有项目加小功能、复杂 bug），逐步推演会打开的全部文件和委托次数，算总字节。
- [ ] **Step 3: A.3 术语清单（合并前）**。对 requirements、system-design、dev-tasks、test-cases、test-run、verify、pipeline、feature、bugfix 的 SKILL.md，列出自造术语和非通用缩写（如 ceremony、质量地板、Sprint Contract、review_profile 档名）及其定义处。
- [ ] **Step 4: A.4 扫描基线**。跑设计稿 §8.3、§8.4 的三条 `rg` 命令，记录命中数；跑 `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`，记录输出（基线：blocker=0 warning=5，退出码 0）。
- [ ] **Step 5: 提交**

```bash
git add docs/superpowers/specs/2026-12-17-roles-consolidation-appendix.md
git commit -m "docs(spec): 冻结角色收拢一期的读入量、术语与扫描基线"
```

### Task 1: 共享层：角色表、台账写权、子指令规则

**Files:**
- Modify: `skills/shared/constraints.md`（§3 委托规则、`task/intent-normalization`、§并行工作区 `parallel/roles`、§任务台账协议、frontmatter `spec_version`）
- Modify: `skills/adversarial-review/SKILL.md:30-34`（删 `## 角色` 段）

**Interfaces:**
- Produces（后续任务链接这些名字，⛔ 不复述内容）：
  - `task/roles`：§3 下新小节「### 角色与验收」，按设计稿 §5 的列（角色 / 流程 skill / 产出 / 谁验收 / 必须问用户的点）写表。
  - `ledger/state-writers`：放在「### 任务台账协议」里，按设计稿 §5a 写：定义类字段不收口；状态类字段只由①顶层会话、②驱动 dev-workflow 的会话（限它这一批任务）写；其余子代理把迁移放进 `summary.details` 交回派它的会话，逐级上交。各 skill 统一用这句链接：「状态改动按 [constraints.md § 任务台账协议 `ledger/state-writers`](…)：无权时交回派你的会话」。
  - `parallel/roles` 改为只管 worktree 并行时的文档写权和派单，台账状态写权改为指向 `ledger/state-writers`。

- [ ] **Step 1: 写 `task/roles`、`ledger/state-writers`，改 `parallel/roles`**。
- [ ] **Step 2: 改 `task/intent-normalization`**：删掉「选阶段 / 选维度 / 选子集参数……不在本规则内……可在用户面文档作为可发现性入口列出」这一条，改为设计稿 §6 的规则（角色 skill 无阶段 / 维度 flag，阶段由 devdocs 状态和原话决定并写依据，拿不准按 `confirm/route-proposal`；内部调用把阶段写进握手 `task`）。
- [ ] **Step 3: bump**：`spec_version: shared-constraints.v21`，`spec_version_notes` 顶部加一行 `v21 = 新增 task/roles、ledger/state-writers；角色 skill 取消阶段 / 维度 flag`。
- [ ] **Step 4: 删 adversarial-review 的 `## 角色` 段**。
- [ ] **Step 5: 验证**

Run: `rg -n 'task/roles|ledger/state-writers' skills/shared/constraints.md && rg -n '^## 角色' skills/adversarial-review/SKILL.md; git diff --check`
Expected: 两个 rule id 各至少一处定义；adversarial-review 无输出；diff 检查无输出。

- [ ] **Step 6: 提交** `refactor(shared): 角色表与台账状态写权收口，取消角色 skill 的阶段参数`

### Task 2: 架构师：dev-tasks 并入 system-design

**Files:**
- Move: `skills/dev-tasks/templates/*` → `skills/system-design/templates/`；`skills/dev-tasks/references/*` → `skills/system-design/references/`（`realign.md` 与 system-design 已有的同名文件合并为一份）
- Create: `skills/system-design/references/task-breakdown.md`（原 dev-tasks SKILL.md 的任务分层、依赖、粒度、模板说明）
- Modify: `skills/system-design/SKILL.md`（全文重写）
- Delete: `skills/dev-tasks/`

**Interfaces:**
- Consumes: Task 1 的 `task/roles`、`ledger/state-writers`。
- Produces: system-design 有两个阶段，阶段名固定为「设计」「拆任务」（其他任务和握手 `task` 用这两个词）。拆任务阶段的前置条件：有 01 和 02，且 03 已有任务要引用的测试编号（见 system-design SKILL.md）。

- [ ] **Step 1: `git mv` 搬模板与 references**，修正被搬文件里的相对链接。
- [ ] **Step 2: 重写 SKILL.md**：开头一段写职责与产出（链接 `task/roles`，不复述）；阶段判断表（依据列：01/02/03/04 是否存在、握手 `task`、原话）；每阶段的确认点与要交的证据；去掉全部用户面 flag，含 `--realign`（realign 改由握手 `task` 指示，细则在 `references/realign.md`）；写任务状态的句子改为 `ledger/state-writers` 的链接句；删 `## 角色` 段。dev-tasks 中 `ceremony: fast` 等段按设计稿 §8.7 处理术语。
- [ ] **Step 3: 删 dev-tasks 目录**：`git rm -r skills/dev-tasks`。
- [ ] **Step 4: 验证大小与防膨胀**

Run: `wc -lc skills/system-design/SKILL.md; python3 skills/pipeline/scripts/health-lint.py --skills-dir skills | rg 'system-design' ; rg -n -- '--[a-z][a-z-]*' skills/system-design/SKILL.md`
Expected: ≤ 500 行、≤ 24 000 字节；health-lint 对 system-design 无 `skill/size-cap`、`skill/dead-link`；flag 命中只剩 git / keel CLI 参数。然后按附录 A.1 复测「设计」「拆任务」两阶段的读入字节，结果追加到附录 B.1；任一阶段超过基线就继续删，删不动的列出来停下问用户。

- [ ] **Step 5: 提交** `refactor(system-design): 吸收 dev-tasks，按设计 / 拆任务两阶段组织`（说明里列出删掉的规则及依据）

### Task 3: QA：test-cases、test-run 并入 verify

**Files:**
- Move: `skills/test-cases/templates/*`、`skills/test-run/templates/test-report-template.md` → `skills/verify/templates/`；`skills/test-cases/references/*`、`skills/test-run/references/*` → `skills/verify/references/`
- Create: `skills/verify/references/case-design.md`（原 test-cases）、`skills/verify/references/run-and-accept.md`（原 test-run 与 verify 的实现 / UI 维度，含选受影响测试、回退全量、`trace_pending`）、`skills/verify/references/consistency.md`（原 verify 的文档对齐、开发就绪 D1~D5、schema-drift；D4 保留）
- Modify: `skills/verify/SKILL.md`（全文重写）
- Delete: `skills/test-cases/`、`skills/test-run/`

**Interfaces:**
- Consumes: Task 1 的 `task/roles`、`ledger/state-writers`；Task 2 的阶段名「拆任务」。
- Produces: verify 的阶段名固定为「用例设计」「运行与验收」「文档对齐」「开发就绪」「清审」「schema 漂移」（握手 `task` 与其他 skill 用这些词）。产出：03、05 测试报告、verify-report、readiness-report。dev-workflow 将来要链接的是 `skills/verify/references/run-and-accept.md`（文件名固定，§7 需协调依赖它）。

- [ ] **Step 1: `git mv` 搬模板与 references**，修相对链接。
- [ ] **Step 2: 重写 SKILL.md**：职责与产出（链接 `task/roles`）；阶段判断表（依据列：03 是否存在、有无代码提交、任务台账状态、握手 `task`、原话；原话含旧参数名如 `--readiness` 时按同义词理解；拿不准按 `confirm/route-proposal`，先报所选阶段与依据）；每阶段的证据要求；清审阶段写明结论交回派它的会话（链接 `ledger/state-writers`），不再写「唯一写例外」；去掉全部用户面 flag。
- [ ] **Step 3: 删目录**：`git rm -r skills/test-cases skills/test-run`。
- [ ] **Step 4: 验证大小与防膨胀**

Run: `wc -lc skills/verify/SKILL.md; python3 skills/pipeline/scripts/health-lint.py --skills-dir skills | rg 'verify/'; rg -n -- '--[a-z][a-z-]*' skills/verify/SKILL.md`
Expected: 同 Task 2 Step 4。按附录 A.1 复测「用例设计」「运行与验收」「文档对齐」「开发就绪」「清审」各阶段的读入字节，追加到附录 B.1；超过基线的处理同 Task 2。

- [ ] **Step 5: 提交** `refactor(verify): 吸收 test-cases、test-run，按阶段组织 QA`（说明里列出删掉的规则及依据）

### Task 4: BA：requirements 去子指令、简化表述

**Files:**
- Modify: `skills/requirements/SKILL.md`、`skills/requirements/references/{realign.md,design-context.md,ac-quality-rubric.md}`

**Interfaces:**
- Consumes: Task 1；Task 2、3 的阶段名（引用 system-design / verify 时用）。
- Produces: requirements 的模式名固定为「初始」「增量」「背景信息」「设计资产更新」（去掉 `--context`、`--update-design`、`--realign` 之后，调用方在握手 `task` 里用这些词）。

- [ ] **Step 1: 去 flag**：`--context`、`--update-design`、`--realign` 改为按原话和握手 `task` 判断模式，写依据。
- [ ] **Step 2: 改引用**：`dev-tasks` → system-design（拆任务阶段），`test-cases` → verify（用例设计阶段）。
- [ ] **Step 3: 删 `## 角色` 段，按设计稿 §8.7 处理术语**。
- [ ] **Step 4: 验证**

Run: `wc -lc skills/requirements/SKILL.md; rg -nw 'dev-tasks|test-cases|test-run' skills/requirements; rg -n -- '--[a-z][a-z-]*' skills/requirements/SKILL.md`
Expected: ≤ 500 行、≤ 24 000 字节；第二条只剩 devdocs 文件名；第三条只剩外部工具参数。复测「需求」阶段的读入字节，追加到附录 B.1，不得超过 A.1。

- [ ] **Step 5: 提交** `refactor(requirements): 去掉模式参数，改按原话与握手判断`

### Task 5: 编排：pipeline

**Files:**
- Modify: `skills/pipeline/SKILL.md`、`skills/pipeline/references/{realign.md,realign-scope-health.md}`
- Modify: `skills/shared/scripts/checks/devdocs-layout:5,20,40`（提示文案）、`adapters/README.md:53`

**Interfaces:**
- Consumes: Task 1~4 的阶段名与模式名。
- Produces: pipeline 场景名保留为内部路由名（init / feature / bugfix / verify / close / insights / design / backlog / realign）；init 链路写成 `requirements → agent-memory → system-design（设计）→ verify（用例设计）→ system-design（拆任务）→ verify（开发就绪）→ dev-workflow → verify（运行与验收）→ verify（文档对齐）→ sync`（verify 每次委托只写一个阶段，多阶段拆成多次委托）。

- [ ] **Step 1: 改链路与入口表**：用 Task 2、3 的阶段名替换 `test-cases`、`dev-tasks`、`verify --x`；用户面语法块（`/pipeline realign [--scope=…]` 等）改为自然语言说明，health-lint 的命令行参数作为工具参数保留在 reference。
- [ ] **Step 2: 写状态的句子**（`migrate`、`.devdocs-realign-ack`）改为 `ledger/state-writers` 的链接句。
- [ ] **Step 3: 压到上限**：现 27 035 字节，压到 ≤ 24 000，按设计稿 §8.7 处理术语。
- [ ] **Step 4: 改 hook 提示**：`devdocs-layout` 第 40 行改为不带 flag 的说法（如「要处理，请让 pipeline 做一次文档健康回扫」），同步第 5、20 行注释和 `adapters/README.md:53`。
- [ ] **Step 5: 验证**

Run: `wc -lc skills/pipeline/SKILL.md; bash -n skills/shared/scripts/checks/devdocs-layout; bash skills/shared/scripts/checks/test-checks.sh; bash scripts/check-adapters.sh; for c in agy claude codex; do bash adapters/$c/test.sh; done; node adapters/opencode/test.mjs; node adapters/pi/test.mjs`
Expected: SKILL.md ≤ 500 行、≤ 24 000 字节；所有脚本退出码 0。

- [ ] **Step 6: 提交** `refactor(pipeline): 按角色阶段改写路由，去掉用户面参数`

### Task 6: 编排：feature 与 bugfix

**Files:**
- Modify: `skills/feature/SKILL.md`、`skills/feature/references/full-mode-steps.md`、`skills/feature/templates/feature-log-template.md`、`skills/bugfix/SKILL.md`

**Interfaces:**
- Consumes: Task 1~3（阶段名；模板路径 `skills/verify/templates/`、`skills/system-design/templates/task-template.md`）。

- [ ] **Step 1: feature 轻量模式**：删掉自带的用例与任务格式，改为链接 verify、system-design 的模板（设计稿 §8 末条）。
- [ ] **Step 2: 改引用与 flag**：`dev-tasks` / `test-cases` 改为角色加阶段；`/feature F-XX realign` 等用户面语法改为自然语言；bugfix「复杂 Bug 必须走 `/dev-tasks`」改为 system-design 的拆任务阶段。
- [ ] **Step 3: 按设计稿 §8.7 处理术语**（如 Lite / Standard / Deep 与 `ceremony` 两套名字是否同指一事）。
- [ ] **Step 4: 验证**

Run: `wc -lc skills/feature/SKILL.md skills/bugfix/SKILL.md; rg -nw 'dev-tasks|test-cases|test-run' skills/feature skills/bugfix; rg -n -- '--[a-z][a-z-]*' skills/feature/SKILL.md skills/bugfix/SKILL.md`
Expected: 均 ≤ 500 行、≤ 24 000 字节；第二条只剩 devdocs 文件名；第三条只剩外部工具参数。

- [ ] **Step 5: 提交** `refactor(feature,bugfix): 改用角色阶段，轻量模式链接角色模板`

### Task 7: 其他调用方与文档

**Files:**
- Modify: `skills/{sync,insights,retrofit,agent-memory,backlog,board,compound,onboard,refactor,testing-guide,code-quality,ui-orchestrator}/**` 中引用已删 skill、带 flag 调用角色 skill、或写台账状态的地方（清单用下面 Step 1 的命令生成）
- Modify: `skills/shared/devdocs-layout.md`（文件归属列 `test-cases`、`dev-tasks` → `verify`、`system-design`）
- Modify: `README.md`、`docs/architecture.md`、`docs/workflows.md`、`AGENTS.md`（若有 skill 名）
- Modify（仅当 Step 3 检查失败）: `skills/pipeline/scripts/health-lint.py`

**Interfaces:**
- Consumes: Task 1~6 的全部名字。

- [ ] **Step 1: 生成清单**

Run: `rg -lw 'dev-tasks|test-cases|test-run' skills README.md docs/architecture.md docs/workflows.md AGENTS.md -g '!skills/{dev-workflow,dev-flow}/**' -g '!skills/shared/scripts/**'; rg -l -- '/(requirements|system-design|verify|pipeline|feature|bugfix)\b[^\n]*--[a-z]' skills README.md docs/workflows.md docs/architecture.md -g '!skills/{dev-workflow,dev-flow}/**'; rg -l 'keel (task (set|archive|commit)|backlog (park|note|reactivate|close|supersede)|migrate)' skills -g '!skills/{dev-workflow,shared}/**'`

- [ ] **Step 2: 逐个改**：skill 引用改为角色加阶段；flag 调用改为握手 `task` 写阶段；写台账状态的句子改为 `ledger/state-writers` 链接句。README 的 skill 索引删掉三个已删 skill，写一句去向（「dev-tasks 并入 system-design，test-cases、test-run 并入 verify」）。
- [ ] **Step 3: 验证**

Run: `python3 skills/pipeline/scripts/health-lint.py --skills-dir skills; bash scripts/check-python.sh; git diff --check`
Expected: 与附录 A.4 的 health-lint 基线（blocker=0 warning=5）相比，新增命中只出现在 `skills/dev-workflow/**`、`skills/dev-flow/**`（§7 需协调）；verify、pipeline 的 `skill/size-cap` 消失；check-python 通过。若改了 health-lint.py，`python3 skills/pipeline/scripts/health-lint.py --selftest` 通过。

- [ ] **Step 4: 提交** `refactor: 调用方改用角色阶段，台账状态写入改链接真源`

### Task 8: 完成证明

**Files:**
- Modify: `docs/superpowers/specs/2026-12-17-roles-consolidation-appendix.md`（附录 B）

- [ ] **Step 1: B.1 单阶段读入**：汇总 Task 2~4 的复测，和 A.1 逐行对比，全部 ≤ 基线。
- [ ] **Step 2: B.2 场景读入**：按 A.2 的三个请求重新推演，列出打开的全部文件、委托次数、总字节，和 A.2 对比，如实报告。
- [ ] **Step 3: B.3 推演记录**：三个请求只用自然语言、不带 flag，写出每一步调哪个角色、进哪个阶段、读哪份 reference、在哪停下问人、产出哪些编号与放行证据；核对 01→02→03→04→readiness-report 的编号引用闭合；复杂 bug 场景走到「dev-workflow 中途调 verify 清审，结论交回 dev-workflow 驱动会话落账」这一步（Review Focus 2）。
- [ ] **Step 4: B.4 扫描**：跑设计稿 §8.3、§8.4 的三条命令，每个命中写一句理由；通过条件按设计稿原文判定。
- [ ] **Step 5: B.5 术语**：按 §8.7 列合并后的术语清单，和 A.3 对比，标出每个术语的去向；按 `skills/doc-organization/SKILL.md` 审一遍，问题逐条列出。
- [ ] **Step 6: 全量检查**

Run: `git diff --check main...; bash scripts/check-python.sh; bash scripts/check-adapters.sh; bash skills/shared/scripts/checks/test-checks.sh; for c in agy claude codex; do bash adapters/$c/test.sh; done; node adapters/opencode/test.mjs; node adapters/pi/test.mjs; python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`
Expected: health-lint 以外全部退出码 0；health-lint 有警告时退出码为 1，判据是相对 A.4 基线无新增命中（§7 需协调文件除外）。

- [ ] **Step 7: 提交** `docs(spec): 角色收拢一期完成证明`
