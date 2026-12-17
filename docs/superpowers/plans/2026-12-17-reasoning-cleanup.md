# 规格只约束流程：清理替模型推理规则 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按设计稿把约 85 条替模型推理的规则分 4 批删除、降级或改写为"提议 + 依据 + 确认"，不留副本，不破坏消费它们的门与路由。

**Architecture:** 纯规格改动（Markdown）。每批一个提交并升插件版本；"测试"是改动前后的 grep 基线与消费方走读。共享层只新增一条 `confirm/route-proposal`，各 skill 只引用不复述。

**Tech Stack:** Markdown 规格；git；`rg`/`grep`。不改 `*.py` 与 hooks。

**Spec:** `docs/superpowers/specs/2026-12-17-reasoning-cleanup-design.md`（§5 条目清单是每批的权威范围，§3/§10 是 D1–D5 决定）

## Global Constraints

- 用户原则（逐字）：「规格只约束流程/编排（走哪些环节、谁判档、何时停、何时问用户、确认点要带的事实与证据链、完成/对齐要可复算的证明）；环节内的分析、推理、取舍……由模型自行裁量。流程层不允许裁量。」
- 不改：§2 非目标列出的 fix/process-gates 三处；所有 `[移交]` 行（prd、prd-brainstorm、prd-parser、requirements、pipeline 中与 prd 衔接的路由）；§8 记录项。
- 一条规则只写一处：改前 grep 全部复述，副本独有信息先并入真源再删副本（AGENTS.md「一条规则只写一处」）。
- 不新建 reference 文件；METHOD 类默认删，只在本 skill 已有 reference 可放时移入。
- 每批一个提交，Conventional Commits，中文；版本号 = 提交时 main 上最新值 +0.0.1，同步 `.claude-plugin/plugin.json` 与根 `plugin.json`。
- 各 skill `spec_version` 只在删到模板必填结构或 realign 硬校验时 bump（设计稿 §10）。
- SKILL.md ≤ 500 行；不 push，不合并 main。
- 行号以 main aa790a3 为准；原文与设计稿不符时以原文为准，写进提交说明。

## Review Focus

1. **无人值守/headless 遇到档位判断**：应取保守档并交代继续执行，而不是按 `confirm/headless-fail-safe` 返回 partial——Task 2 的共享规则必须明确排除，并在 Task 5 走读验证。
2. **函数 60 行、有测试的提交**：dev-workflow 提交门不得再判 Blocker；任何残留副本（onboard 模板、任务卡模板、mte-examples、refactor）都会让门照旧阻断——Task 1 的残留 grep 覆盖。
3. **渲染进用户项目的模板**仍带被删的数字或"摘录自本表"镜像——Task 1/2/3 每批 grep `skills/*/templates/`。
4. **refactor:191 确认点的 P0/P1 选项**在阈值改写后失去含义——Task 1 改写后必须仍能从 code-quality 新分级推出。
5. **verify:177 对增量设计判定项的检查**在删决策树叶子后找不到判定项——Task 3 改后走读 verify:177。

---

### Task 0: 起点与基线

**Files:** 无改动。

- [ ] **Step 1: 确认 fix/process-gates 已落地**

Run: `git log --oneline -5 main; grep -n '"version"' .claude-plugin/plugin.json`
Expected: main 上有 fix/process-gates 的提交，版本 ≥ 3.3.7。没有 → 停下告诉用户，不动 skill 文件。

- [ ] **Step 2: rebase**

Run: `git rebase main`
Expected: 成功；冲突只可能在设计稿目录外，出现即停下报告。

- [ ] **Step 3: 核对并行会话改过的行**

Run: `git log main --since=2026-12-17 --name-only --oneline -- skills/test-cases skills/feature skills/system-design/references/incremental-design.md`
记录被改文件与区间；Task 2/3 碰 `incremental-design.md` 和 `test-cases` 时避开这些区间。

- [ ] **Step 4: 记基线**

Run（保存到 `$BB_THREAD_STORAGE/baseline.txt` 或 `/tmp/keel-handoff/baseline.txt`）:
```bash
for p in '150 行' '> 5 文件' '2 个以上' '超过 5 条' '质量锚点' '视角：' '判断倾向' '至少 1 个集成测试' '依赖层级' '最多 10 行' '摘录自本表' '不确定时默认 guarded'; do printf '%s: ' "$p"; grep -rln -- "$p" skills | tr '\n' ' '; echo; done
```
后续每批的"残留检查"与此对比。

---

### Task 1: 批 1——提交门这一组（D3）

**Files:**
- Modify: `skills/code-quality/SKILL.md`（核心阈值表 :33-45、反馈分级表、:51、:58、:234）
- Modify: `skills/testing-guide/SKILL.md`（核心阈值表 :52 起）
- Modify: `skills/dev-workflow/references/verification-flow.md:280-283`
- Modify: `skills/onboard/SKILL.md:232-237`、`skills/dev-tasks/templates/task-template.md:110-121`
- Modify: `skills/code-quality/references/mte-examples.md:169`、`skills/refactor/SKILL.md:126-134,301`
- Modify: `skills/testing-guide/templates/mutation-testing.md:675`、`skills/testing-guide/templates/e2e-testing.md:27`
- Modify: `skills/ui-orchestrator/references/ui-quality-checklist.md:61`（路径以 grep 为准）
- Check only: `skills/dev-workflow/SKILL.md:266,306`、`skills/dev-workflow/references/auto-mode.md:119`

**Interfaces:**
- Produces: code-quality 谓词「超最大值 → [Suggestion]，须拆分或写明理由」；testing-guide 谓词「有覆盖率/变异报告时，低于最低值 → [Blocker] 并引用报告数字；无报告 → [Suggestion] 附理由」；code-quality 反馈分级表中 Blocker 仅限安全、正确性、质量地板（constraints §review_profile 质量地板 5 条）。Task 3/4 及 refactor 引用这些名字，不复述数字。

- [ ] **Step 1: grep 副本清单**

Run: `grep -rn "50 行\|5 个\|3 层\|500 行\|80%\|60%\|Rule of Three\|摘录自本表" skills | grep -v "/prd\|requirements/"`
Expected: 列出的位置 ⊆ 上面 Files；多出的加入本任务并在提交说明注明。

- [ ] **Step 2: 改 code-quality 真源**：阈值表留作参考数值，改谓词为上面 Produces 的措辞；删"<3 处禁止提前抽象"、"待迁移"注与"摘录自本表"镜像许可；:51 只留"依赖接口不依赖实现"；删 :58 名长实证数字。

- [ ] **Step 3: 改 testing-guide 真源**：谓词改为 Produces 措辞；删"摘录自本表"镜像许可。

- [ ] **Step 4: 改消费方与副本**：verification-flow:280-283 改为指向两张表的新谓词（不复述数字）；onboard 与 task-template 中的阈值行改为一行指针（`见 /code-quality、/testing-guide 核心阈值表`）；mte-examples:169 删 Blocker 断言；refactor:126-134 的 P0/P1 映射改为"P0 = code-quality 判 Blocker 的项，P1 = Suggestion 项"，删 ≤50 行手法验证（:301），完成证明保留"测试通过 + 覆盖不降"；mutation-testing 第二套刻度删；e2e-testing P1 ≥80% 删；ui-quality-checklist:61 改 Suggestion 附理由。

- [ ] **Step 5: 消费方走读**

读 `dev-workflow/SKILL.md:266,306`、`auto-mode.md:119`、`refactor/SKILL.md:191`。
Expected: 门仍按"有 Blocker 不提交"工作；refactor:191 的 P0/P1 选项能从 Step 4 的映射推出。不成立 → 改到成立。

- [ ] **Step 6: 残留检查**

Run: Step 1 的命令 + `git diff --check` + `wc -l skills/*/SKILL.md | sort -n | tail -3`
Expected: 只剩两张真源表里的数字；diff 无空白错误；SKILL.md ≤ 500 行。

- [ ] **Step 7: spec_version 判定**：`grep -n "阈值\|50 行\|80%" skills/dev-tasks/references/realign.md skills/onboard/references/realign.md`；命中硬校验才 bump 并补 Migration Matrix，否则提交说明写"copyedit，不 bump"。

- [ ] **Step 8: 升版本并提交**

```bash
# version = 当时 main 最新 +0.0.1，两份 plugin.json 同步
git add -A skills .claude-plugin/plugin.json plugin.json
git commit -m "refactor(keel): 代码形状阈值降为 Suggestion，覆盖率有报告才判 Blocker，收回阈值副本，版本升到 <x.y.z>"
```

---

### Task 2: 批 2——决定流程走向的规则（D1/D2/D5 + 共享规则）

**Files:**
- Modify: `skills/shared/constraints.md`（§5 新增条目、:10 `spec_version`、:235 scope-inflation）
- Modify: `skills/dev-tasks/SKILL.md:101,146-152`、`skills/dev-tasks/templates/archive-rules.md:17`
- Modify: `skills/dev-workflow/references/task-orchestration.md:133`
- Modify: `skills/refactor/SKILL.md:228-235`、`skills/bugfix/SKILL.md:147-160`、`skills/insights/SKILL.md:387-398`
- Modify: `skills/system-design/references/incremental-design.md:175`（避开 Task 0 Step 3 记录的区间）
- Modify: `skills/verify/SKILL.md:213`、`skills/verify/templates/verify-report.md:35`
- Modify: `skills/ui-orchestrator/SKILL.md:78` 附近路由表
- Modify: `skills/pipeline/references/realign-scope-health.md:187`

**Interfaces:**
- Produces: 规则 id `confirm/route-proposal`（constraints §5，`[新增]`），`spec_version: shared-constraints.v18`。各 skill 引用形式：`按 [confirm/route-proposal](../shared/constraints.md) 提议，在 <本 skill 确认点> 裁定`。

- [ ] **Step 1: 写共享规则**（设计稿 §4 原文，加 D5 一句）

在 constraints §5「headless 模式」之后加：

> `confirm/route-proposal` [新增]：决定流程走向的判断（升降档、转路由、跳过或退回环节）由模型提议并附依据，在所属 skill 的确认点（含最终确认摘要）由用户裁定；⛔ 不得用条数、行数、比例等计数规则代替判断。无确认点（`ceremony=fast`、无人值守、headless）时取更保守的一侧——拿不准是否命中更重一档的信号就取更重一档——并按 `fast 免确认不免交代` 写明选择与依据；这类判断不属于 `confirm/headless-fail-safe` 的"必须确认项"，不因此返回 partial。

`spec_version` 改 v18。:235 scope-inflation 删"≥10N"数字与"本仓实证"案例行，保留"改动面明显超出诉求时停下确认"。

- [ ] **Step 2: 各 skill 改为引用**：每处删计数/字数/比例规则与枚举路由表，换成上面的引用形式 + 本 skill 确认点；信号清单若保留只留在 dev-tasks（唯一源），task-orchestration:133 改为"按 dev-tasks 风险信号复核，只升不降"，删数字；dev-tasks 删"不确定时默认 guarded"与组合规则；verify:213 删表，写"传了 `--live` 就执行；无可交互界面时报告写明未实测及理由"（无浏览器 MCP 降级保留）；verify-report:35 删条数；realign-scope-health:187 删分数阈值只报违规项；archive-rules:17 改指针到 `sync/references/archive.md` 并删数字；bugfix:147-160 只删"任一命中必须"，不碰 :56/:72/:103/:452 的矛盾（§8）。

- [ ] **Step 3: 确认点存在性走读**：对 Step 2 每处，指出引用的确认点 file:line。
Expected: 每处都有现成确认点或最终确认摘要；找不到 → 不新增确认点，改为按共享规则的无确认点分支交代，并在提交说明列出。

- [ ] **Step 4: 残留检查**

Run: `grep -rn "150 行\|> 5 文件\|2 个以上\|超过 5 条\|最多 10 行\|不确定时默认 guarded\|10N\|< *60\|< *40" skills | grep -v "/prd\|requirements/"` + `git diff --check`
Expected: 无命中（health-lint 实现文档中的无关数字除外，逐条说明）。

- [ ] **Step 5: 复述检查**：`grep -rn "route-proposal" skills` 只在 constraints 有规则正文，其他均为引用一行。

- [ ] **Step 6: spec_version 判定**（同 Task 1 Step 7，覆盖 dev-tasks、verify、system-design、insights、bugfix 的 realign.md）

- [ ] **Step 7: 升版本并提交**：`refactor(keel): 流程走向判断改为提议+依据+保守档，新增 confirm/route-proposal（共享约束 v18），版本升到 <x.y.z>`

---

### Task 3: 批 3——被消费的规则连同消费方

**Files:**
- Modify: `skills/system-design/references/incremental-design.md:117,136-152`（保留 :128-134 判定项表与 :155-156）
- Modify: `skills/system-design/references/solid-principles-guide.md:19-25,64-71`、`skills/system-design/references/design-review.md:18-24`、`skills/system-design/templates/design-template.md:110,392,§5.1`
- Modify: `skills/system-design/SKILL.md:309-311`、`skills/code-quality/references/mte-rubric.md:22`
- Modify: `skills/adversarial-review/references/finding-verification-rubric.md:22,36,56`、`skills/adversarial-review/SKILL.md:100`、`skills/adversarial-review/references/external-reviewer-integration.md:458` 附近
- Modify: `skills/compound/SKILL.md:151`
- Modify: `skills/test-cases/SKILL.md:304-306`、`skills/test-cases/templates/{e2e-test-template.md:158,integration-test-template.md:20,test-cases-template.md:60}`

**Interfaces:**
- Consumes: Task 1 的 code-quality 新谓词（mte-rubric 引用）。
- Produces: 审查维度唯一源 = `external-reviewer-integration.md` 外部 brief；P2 定义 =「影响正确性或已声明需求但不阻断」。

- [ ] **Step 1: 增量设计**：删决策树叶子结论与 :117 配方，保留判定项表与"回答判定项并写进 ADR"。走读 `verify/SKILL.md:177`，Expected: 它检查的判定项仍存在且名称一致。
- [ ] **Step 2: SOLID / design-review / 分层**：删数字阈值与"超标强制 ADR"，保留三态 + 理由与 DIP；复杂度分级表只留 solid-principles-guide 一处，design-review 改指针并删提问配额；system-design:309-311 删；design-template §5.1 与 :110 标"示例，按项目实际"，:392 删依赖层级数字；mte-rubric:22 只留"依赖接口不依赖实现"。
- [ ] **Step 3: adversarial-review**：P2 定义改为 Produces 措辞并与 rubric:107 门槛对照一致；最佳实践类归 P3；维度只留外部 brief，SKILL:100 与 rubric:22/:56 的验证思考清单、强制成因分析删，保留门槛、判定类别、证据要求、严重度。走读 SKILL:329/357 的 health_score，Expected: 计分仍只引用 P1/P2/P3 名称。
- [ ] **Step 4: compound**：保留"发现 verify 盲区就追加到 verify-blindspots.md"；删必答四维与固定子问题。走读 `verify:80,393` 与 `--check` 入口，Expected: 消费的产物名与位置不变。
- [ ] **Step 5: test-cases**：删 IT/旅程数量配额与三模板副本；保留 :316"每条 AC 至少 1 个用例"与"100% AC"列；"Journey 串联 ≥2 US"是定义，保留。避开 fix/process-gates 改过的区间。
- [ ] **Step 6: 残留检查**：`grep -rn "依赖层级\|至少 1 个集成测试\|2-3 条\|方法数" skills | grep -v "/prd\|requirements/"` + `git diff --check`，Expected: 无命中或逐条说明。
- [ ] **Step 7: spec_version 判定**（system-design、test-cases 的 realign.md；模板删配额行一般属 copyedit）
- [ ] **Step 8: 升版本并提交**：`refactor(keel): 被门与路由消费的推理规则连同消费方改写，审查维度收为一处，版本升到 <x.y.z>`

---

### Task 4: 批 4——方法、配额、人设

**Files:** 设计稿 §5 批 4 表中所有非 `[移交]` 行（人设句 7 个 SKILL.md；质量锚点 `dev-tasks:83`、`test-cases:143`、`verify:375` 及 grep 出的其余非 prd/requirements 副本；`bugfix:106,165-170,466`；`system-design:223-243,364`；`verify:335-341,362` 与 `verify/templates` 对应 :237-245；`dev-tasks:67`；`commit-convention:52`；`code-quality/references/naming-examples.md:22`；`testing-guide:269`；`agent-memory/templates/best-practices.md:69,115` 与 `devdocs-state-template.md:17`；`system-design/templates/design-template.md:21`、`log-design-guide.md:55,61`；`code-quality/references/refactor-signals.md:25,46`；`shared/constraints.md:225,391`）

- [ ] **Step 1: grep 定位**：`grep -rn "视角：\|判断倾向\|质量锚点\|不低于首批\|身份：" skills | grep -v "/prd\|requirements/"`，与 Files 对齐，多出的并入。
- [ ] **Step 2: 删人设与倾向句**，职责边界半句保留为一行边界（"不加推荐""你是协调者不是审查者"等）。
- [ ] **Step 3: 删方法与配额**：按 Files 逐处；bugfix 保留根因证明门（:110-111）与 2 轮停止确认（:74-75）；system-design 以 :125"何时需要你拍板"为唯一真源；dev-tasks:67 去 ⛔ 并与 :56 一致；testing-guide 命名模板改为示例；agent-memory 60 行上限保留、只收回其副本，`:15` 10/40 KiB 保留。
- [ ] **Step 4: constraints 维护者内容**：:225 写作自检、:391 review lens 三问改为维护者指引措辞（明确"不在执行期逐条执行"）或删；不 bump（Task 2 已到 v18，若本批改动语义则 v19 并说明）。
- [ ] **Step 5: 残留检查**：Step 1 命令无命中（边界半句除外）；`git diff --check`；SKILL.md ≤ 500 行。
- [ ] **Step 6: 升版本并提交**：`refactor(keel): 删除人设句、固定提问、配额与思考步骤，交还模型裁量，版本升到 <x.y.z>`

---

### Task 5: 行为走读与独立审查

**Files:** 无改动（审查发现的修复另起提交）。

- [ ] **Step 1: 走读三个代表任务**（按新规格逐步推演，写进 `/tmp/keel-handoff/walkthrough.md`）
  1. 任务卡有 3 个 guarded 信号且疑似涉及并发、`ceremony=fast`：Expected 提议 audit，在最终确认摘要与 04 开头交代依据；无人值守下取 audit 继续，不返回 partial。
  2. 一次提交含 60 行函数、测试全绿、无覆盖率报告：Expected 代码形状 Suggestion + 理由，覆盖率 Suggestion，不阻断提交。
  3. headless 跑 `/refactor`，代码有两条"不可测试"特征：Expected 模型判断并附证据，无确认点时取保守侧（先补表征测试而非重写）并交代。
- [ ] **Step 2: 全量残留**：重跑 Task 0 Step 4，与基线对比，剩余命中逐条说明（应只剩真源表、`[移交]` 文件、KEEP 项）。
- [ ] **Step 3: 独立审查**：`codex exec "<逐字引用 Global Constraints 中的用户原则 + 设计稿路径 + 'git diff main...HEAD'；审规则与协议是否闭合：门与路由的消费方是否仍成立、是否留下副本、是否新增了确认点或概念>" < /dev/null`。
Expected: 无 P1；P1 修复后重审，连续两轮出现"修复引入新问题"即停下找用户（feedback：过度工程熔断）。
- [ ] **Step 4: 交付**：向用户报告每批提交、版本号、走读结论、未实测项（无真实项目实跑）与 §8 记录项。
