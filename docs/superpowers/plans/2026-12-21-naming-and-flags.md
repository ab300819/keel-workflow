# 三方审查第二批实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal：** 按设计稿统一档位命名、收掉用户面 flag 和回扫直达入口，并消除 postcheck_pending。

**Architecture：** 只改文字规格。唯一的代码改动是 `health-lint.py` 两处提示文字。每个任务的验收都是一条残留 grep。

**Tech Stack：** Markdown 规格、Python（health-lint 提示文字）。

**Spec：** `docs/superpowers/specs/2026-12-21-naming-and-flags-design.md`

## Global Constraints

- 档位取值：功能模式用 `轻量 / 完整 / 深度`，交互详略用 `少确认 / 默认 / 逐步确认`，`review_profile` 不变。pipeline 回报字段名为 `feature_mode`。
- keel CLI 参数和脚本参数一律不动。
- 授权类动作（写代码仓元信息、外发、豁免、无人值守、提交）只能由用户明说触发，原有确认原样保留。
- 一条规则只写一处，授权规则只引用 `task/intent-normalization` 和 `task/consent-at-action`。
- 分支：`refactor/naming-flags`。完成后快进合入 main，插件升到 3.9.0，constraints 升到 v25，不 push。

## Review Focus

1. 「深度做这个功能」只改功能模式，不改交互详略：检查 `feature/SKILL.md:43` 的独立性那一句仍在。
2. shell 或 linked 项目里说「更新模块描述」，不会写进代码仓：检查 code-self-describe 的写入条件看 capability，不是只看 shell。
3. dev-flow 里说「审一下」，在没有高风险标记时不触发外审：检查两个触发条件都写着「明确要求」。
4. 旧断点续做时不能推出新的授权：检查旧断点对照那一行写了「只翻译值，不推断授权」。
5. agent-memory 的豁免必须由用户提出：检查写明「模型不能自己提出豁免后当作已授权」。

---

### Task 1: 档位命名（设计稿 §1、§2）

**Files：** `skills/shared/constraints.md`（:159-160、:219、spec_version）、`skills/pipeline/SKILL.md`、`skills/feature/SKILL.md`、`skills/feature/references/full-mode-steps.md`、`skills/requirements/SKILL.md`、`skills/verify/references/case-design.md`、`skills/verify/templates/test-cases-template.md`、`skills/dev-workflow/references/task-orchestration.md`（旧断点对照行）

- [ ] 按设计稿表格替换取值。旧断点对照行以「旧断点对照」开头。
- [ ] 验收：设计稿「验证」第 1 步的第二、三条 grep 输出为空；人工过一遍 `grep -rn '为 fast\|fast 时' skills`，剩下的应该只有 review_profile。

### Task 2: 回扫入口（§3）

**Files：** `skills/shared/constraints.md:331-334`、`skills/requirements/references/insights/realign.md`、`skills/verify/SKILL.md`、`skills/dev-workflow/references/realign.md`、`skills/pipeline/references/realign.md`、`skills/feature/SKILL.md`、`skills/bugfix/SKILL.md`、`skills/verify/references/realign.md`、`skills/onboard/SKILL.md`、`skills/onboard/references/realign.md`、`skills/retrofit/SKILL.md`

- [ ] 按设计稿替换。删掉 `realign/deprecated-alias-one-version`。
- [ ] 验收：`grep -rn -- '--realign' skills` 输出为空。

### Task 3: 用户面 flag（§4）

**Files：** 设计稿 §4 表格中列出的 skill，加上 README.md、`docs/architecture.md`、`docs/workflows.md` 和 `health-lint.py:381`、`:639`

- [ ] 逐个 skill 改「运行模式」节和调用方。
- [ ] 验收：设计稿「验证」第 1 步的第一条 grep 逐条分类后，没有用户面 flag。
- [ ] `bash scripts/check-python.sh` 通过。

### Task 4: postcheck_pending 和追溯暂缓（§5）

**Files：** `skills/shared/constraints.md:537`、`:571`，`skills/dev-workflow/SKILL.md:140`

- [ ] 按设计稿替换。验收：`grep -rn postcheck_pending skills` 输出为空。

### Task 5: 收尾

- [ ] 跑 `health-lint --skills-dir skills`，结果应为 0/0；跑 `git diff --check`；检查 SKILL.md 大小没有超过上限。
- [ ] 读规格检查 Review Focus 的五条。
- [ ] 两份 manifest 升到 3.9.0，提交，快进合入 main，不 push。
