# skill 精简 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal：** 按设计稿把 27 个 skill 精简到 21 个，压缩 constraints.md，收掉重复规则，落实用户已定的六项决定，不改变除设计稿列明外的任何行为。

**Architecture：** 纯规格改动（Markdown），外加 health-lint 夹具里一两行 Python 字符串。按设计稿 §5 的顺序分批提交，每个提交单独过检查。

**Tech Stack：** Markdown skill 规格、`skills/pipeline/scripts/health-lint.py`、bash 检查脚本。

**Spec：** `docs/superpowers/specs/2026-12-21-slim-skills-design.md`

## Global Constraints

- ⛔ 不升 `.claude-plugin/plugin.json` 和根 `plugin.json` 的 version；不 push，不合并。
- constraints.md 内容有变时 `spec_version` 从 `shared-constraints.v23` 改为 `shared-constraints.v24`，`spec_version_notes` 只留当前版本一行。
- 产物路径和编号前缀不变：`05-insights.md`、`insights/INS-<N>.md`、`insights/index.md`、`INS-`、`patterns/<slug>.md`、`docs/codebase-insight.md`、pipeline 场景名 `insights`。
- 一条规则只写一处；删副本前先把副本独有的信息移进真源。
- SKILL.md ≤ 500 行，正文 ≤ 24000 字节。
- 提交信息用 Conventional Commits，中文，结尾带 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。

## Review Focus

1. 合并后用户原话「吸收这篇文章的建议」「沉淀一下这轮经验」「盘点一下这个代码库」仍然能命中 requirements、sync、retrofit：description 和选阶段表必须写到这三句话的意思。
2. adversarial-review 去掉 flag 后，`.md` 方案走文本通道、判截断看尾标记；代码文件或默认 diff 走结构化通道、判截断看 `verdict`。两条截断判据都要留在正文里。
3. constraints 里被引用的锚点（`#最小握手协议`、`#9-分层记忆原则…`、`#idscan-word-boundary-新增` 等）在瘦身后仍能解析：health-lint 的 dead-link 不能新增。
4. 渲染进用户项目的模板（system-design 的 task-template、agent-memory 的 devdocs-state-template）里不能出现指向插件内部的相对链接。
5. pipeline 的 close 和 insights 两条链路改写后，委托目标是还存在的 skill，阶段名和目标 skill 选阶段表里的名字一致。

每项的检查都放在对应任务的验证步骤里。

## 公共验证命令（每个任务最后都跑）

```bash
python3 -B skills/pipeline/scripts/health-lint.py --skills-dir skills 2>&1 | tail -1   # 期望 blocker=0 warning=1
git diff --check                                                                       # 期望无输出
```

---

### Task 1：S9 + S10 收副本

**Files：** 14 个含「## 语言 / ## Language」段的 SKILL.md（`testing-guide` 的「### 语言最佳实践」除外）；9 个含完整 yaml-summary-v1 信封示例的 SKILL.md；`skills/dev-workflow/CLAUDE.md`（删除）；`skills/refactor/SKILL.md`、`skills/testing-guide/SKILL.md`。

- [ ] 语言段改为开头说明里的一句「接受中英文提问，中文回复。」（已有同义句的不重复加）。
- [ ] 完整信封示例改为一句链接 `../shared/constraints.md#2-yaml-summary-v1-envelope-ssot`，只保留本 skill 的 `summary.details` 私有字段；pipeline 读取的「待确认事项」字段必须保留。
- [ ] `grep -rn "dev-workflow/CLAUDE.md" skills docs adapters README.md` 为 0 后删除该文件。
- [ ] refactor 的 80% 改为链接 testing-guide 的阈值真源；删掉 testing-guide 里登记的「待清镜像」说明。
- [ ] 验证：`grep -lE "^## (语言|Language)" skills/*/SKILL.md` 为空；`grep -c "80%" skills/refactor/SKILL.md` 为 0；公共验证。
- [ ] 提交 `refactor(skills): 收掉语言段、摘要信封副本与 refactor 的 80% 镜像`。

### Task 2：S1 + 决定 ①②③

**Files：** `verify/SKILL.md`、`system-design/SKILL.md`、`pipeline/SKILL.md`、`bugfix/SKILL.md`、`feature/SKILL.md`、`feature/references/full-mode-steps.md`、`shared/devdocs-layout.md`、`verify/references/case-design.md`。

- [ ] 第 1 项：verify 的旧参数说明改为一句明确的话，见设计稿 §2 S1。
- [ ] 第 2–3 项：各入口首次使用 01～05 时写全称或链 devdocs-layout.md 文件表；05 一律写全文件名。
- [ ] 第 5 项：pipeline:100 的深度档说明改为链 feature；pipeline 委托 feature 时在握手 `task` 写「文档对齐由 pipeline 后置 verify 完成」；full-mode-steps.md 深度档那一步按这句话决定是否另调 verify。
- [ ] 第 9 项：feature 首次出现 F/REQ/AC 处链 requirements 的释义。
- [ ] ①：devdocs-layout.md 写基线项目定义（有 `00-baseline.md` 且无 `01-requirements.md`），feature、bugfix 改为链接；bugfix 删「同时无 01～04」。
- [ ] ②：case-design.md 补用例 P0/P1/P2 各一行，bugfix 严重程度补 P0/P1/P2 各一行。
- [ ] ③：pipeline 摘要字段表 `harness_depth` 只写 feature；bugfix 交「复杂度：简单 / 复杂」。
- [ ] 验证：`grep -n "01～04\|01~04" skills/bugfix/SKILL.md` 不再出现于基线判据；公共验证。
- [ ] 提交 `docs(skills): 编号先定义、基线判据与 P 分档唯一定义、深度档去重复委托`。

### Task 3：⑤ + ⑥ adversarial-review

**Files：** `adversarial-review/SKILL.md`、`references/external-reviewer-integration.md`、`references/cross-validation.md`、`templates/review-report.md`，以及 `grep -rn "F-0\|F-XXX\|health_score" skills/adversarial-review` 命中的其他文件。

- [ ] 审查发现编号 `F-NNN`/`F-XXX` 改为 `AR-NNN`/`AR-XXX`，`health_score` 改为 `issue_score`；sync 的 `health_score` 不动。
- [ ] 运行模式里去掉 `--plan`、`--code`、`--content` 三行，「参数覆盖」改为按设计稿 ⑥ 的通道判断规则。
- [ ] 验证：`grep -rnE "\bF-[0-9X]{3}\b|health_score|--plan|--code|--content" skills/adversarial-review` 为空；`grep -n "END OF REVIEW\|verdict" skills/adversarial-review/SKILL.md` 两类判据都在；正文 ≤ 24000 字节；公共验证。
- [ ] 提交 `refactor(adversarial-review): 审查发现改为 AR 编号、issue_score，去掉三个文件 flag`。

### Task 4：S3 + S4 删 git-safety、commit-convention

**Files：** 删 `skills/git-safety/`、`skills/commit-convention/`；改 `shared/constraints.md`（新增 `commit/style`）、`dev-flow/SKILL.md`、`dev-workflow/SKILL.md` 及其 references、`bugfix/SKILL.md`、`retrofit/SKILL.md`、`code-self-describe/SKILL.md`、`workspace-topology/references/protocol.md`、`README.md`、`docs/architecture.md`、`docs/workflows.md`。

- [ ] constraints 新增 `commit/style`（沿用 git log 风格；无风格用 Conventional Commits；正文写为什么），放在 keel 工具节之前；spec_version 升 v24。
- [ ] 消费方改链或删行；`git rm -r` 两个目录。
- [ ] 验证：`grep -rnE "git-safety|commit-convention" skills adapters README.md docs/architecture.md docs/workflows.md AGENTS.md` 为空；公共验证。
- [ ] 提交 `refactor(skills): 删 git-safety，commit-convention 收为 constraints 的 commit/style`。

### Task 5：S5 删 ui-orchestrator

**Files：** 删 `skills/ui-orchestrator/`；改 `shared/card-flow.md`、`dev-flow/SKILL.md`、`dev-workflow/SKILL.md`（如有）、`refactor/SKILL.md` 与 `references/{devdocs-integration,rewrite-flow}.md`、`system-design/SKILL.md`（含 description）、`system-design/references/design-input-guide.md`、`system-design/templates/task-template.md`（纯文字，不写相对链接）、`insights/` 两处（若 Task 6 未做则先改）、`README.md`、`docs/*`。

- [ ] 「按 ui-orchestrator」改为链 `dev-workflow/references/ui-quality-checklist.md`；视觉设计写「用可用的 UI 设计类 skill」。
- [ ] 验证：`grep -rn "ui-orchestrator" skills adapters README.md docs/architecture.md docs/workflows.md` 为空；task-template.md 无 `](../`；公共验证。
- [ ] 提交 `refactor(skills): 删 ui-orchestrator，引用改指 UI 质量检查清单`。

### Task 6：S6 insights 并入 requirements

**Files：** `skills/insights/` → `requirements/references/external-insights.md` 与 `requirements/references/insights/`；改 `requirements/SKILL.md`（description、选阶段表）、`pipeline/SKILL.md`、`backlog/SKILL.md`、`bugfix/SKILL.md`、`sync/SKILL.md`、`verify/references/{p-severity-rubric,schema-drift}.md`、`verify/templates/verify-report.md`、`agent-memory/templates/devdocs-state-template.md`、`shared/devdocs-layout.md`、`shared/constraints.md`、`README.md`、`docs/architecture.md`。

- [ ] `git mv` 搬文件；SKILL.md 正文改写为 reference（去 frontmatter、去与 feature 重复的架构判定表改为链接）。
- [ ] 决策类洞察改为交 system-design（设计）落 ADR，经验类交 sync（沉淀经验）；需求类照旧写 01；分流确认点不变。
- [ ] requirements 选阶段表加「吸收外部资料」行，description 覆盖外部参考、调研和评审发现。
- [ ] 产物生产方、编号消费方名单改为 requirements；pipeline insights 场景链路改为 requirements（吸收外部资料）。
- [ ] 验证：按设计稿 §5 的调用形式 grep `insights` 只剩保留名；requirements 正文 ≤ 24000 字节；公共验证。
- [ ] 提交 `refactor(skills): insights 并入 requirements 的吸收外部资料阶段`。

### Task 7：S7 compound 并入 sync

**Files：** `skills/compound/` → `sync/references/compound.md`、`sync/templates/`；改 `sync/SKILL.md`、`pipeline/SKILL.md`、`dev-workflow/SKILL.md` 与 `references/{task-orchestration,executor-mode}.md`、`adversarial-review/SKILL.md`、`requirements/references/external-insights.md`、`shared/devdocs-layout.md`、`pipeline/scripts/health-lint.py:813`、`README.md`、`docs/workflows.md`。

- [ ] 搬文件，sync 加「沉淀经验」阶段，description 补「提取可复用经验和模式」。
- [ ] close 链路改为「sync（追溯与审计、沉淀经验）→ onboard」。
- [ ] health-lint 夹具 `| compound |` 改 `| sync |`，跑 `bash scripts/check-python.sh`。
- [ ] 验证：调用形式 grep `compound` 为空；公共验证。
- [ ] 提交 `refactor(skills): compound 并入 sync 的沉淀经验阶段`。

### Task 8：S8 codebase-insight 并入 retrofit

**Files：** `skills/codebase-insight/SKILL.md` → `retrofit/references/codebase-insight.md`；改 `retrofit/SKILL.md`、`onboard/SKILL.md`、`system-design/references/code-structure-conventions.md`、`requirements/{SKILL.md,references/context-mode.md}`、`refactor/references/rewrite-flow.md`、`workspace-topology/references/{protocol,migration}.md`、`pipeline/references/realign.md`、`verify/references/schema-drift.md`、`retrofit/references/*`、`retrofit/templates/baseline-template.md`、`shared/constraints.md`（`readonly/codebase-insight`）、`README.md`、`docs/*`。

- [ ] 搬文件，retrofit 加「只读盘点代码」阶段，description 补「只读分析代码库，生成盘点报告」。
- [ ] 「调 codebase-insight」改为「调 retrofit（只读盘点）」；产物名 `docs/codebase-insight.md` 不变。
- [ ] 验证：调用形式 grep `codebase-insight` 只剩产物路径；公共验证。
- [ ] 提交 `refactor(skills): codebase-insight 并入 retrofit 的只读盘点阶段`。

### Task 9：S2 constraints.md 瘦身

**Files：** `skills/shared/constraints.md`、`docs/architecture.md`（新增「共享约束设计依据」节）。

- [ ] 记录改动前字节数。
- [ ] 按设计稿 §2 S2 的表逐节处理；引用块里含 ⛔/必须的规则先改写进正文。
- [ ] 每移走一个 rule_id 前 `grep -rn "<id>" skills adapters docs/architecture.md README.md` 确认只在 constraints 出现。
- [ ] 验证：health-lint dead-link 不新增；`grep -oE "constraints\.md#[^)]*" -r skills adapters` 每个锚点在新文件里仍有对应标题；记录改动后字节数；公共验证。
- [ ] 提交 `refactor(constraints): 设计依据与维护者规则移到 architecture.md，spec v24`。

### Task 10：S11 Skill 协作表收窄

**Files：** 所有含「## Skill 协作」的 SKILL.md。

- [ ] 逐表只留委托、交回、前置产物行；行内独有信息先移进正文。
- [ ] 验证：公共验证；被删行指向的 skill 若是正文唯一提及处，确认正文已有交接说明。
- [ ] 提交 `refactor(skills): Skill 协作表只留真实的委托与交接`。

### Task 11：全量检查与交接

- [ ] `bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh`、`bash adapters/agy/test.sh` 及其他 `adapters/*/test.*`、`bash scripts/check-python.sh`。
- [ ] 统计改动前后 SKILL.md 总字节、constraints.md 字节、skill 数。
- [ ] 派一个新子代理审查整个分支（对照设计稿和 Review Focus）。
- [ ] 设计稿状态改为「已实施」。
