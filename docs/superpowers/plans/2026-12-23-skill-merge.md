# skill 合并 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按已批准设计稿把 keel 从 21 个 skill 合并为 17 个，删两份旧产物，SessionStart 注入台账进度，分 4 段交付。

**Architecture:** 一份设计、4 段实施；每段是一个任务，单独提交、单独升版本、单独 Codex 审 diff 至 PASS 后再开下一段。逐文件改法、删除范围、测试用例与验证命令以设计稿为准，本计划不复述。

**Tech Stack:** Markdown 规格；Python 3（`keellib/`、`health-lint.py`，unittest）；bash hook 检查脚本。

**Spec:** `docs/superpowers/specs/2026-12-22-skill-merge-design.md`

## Global Constraints

- 每段同步升 `.claude-plugin/plugin.json` 与根 `plugin.json` 的 `version`：段 1 3.13.0、段 2 3.14.0、段 3 3.15.0、段 4 3.16.0。
- constraints `spec_version`：段 1 v29、段 2 v30、段 3 不升、段 4 v31；notes 不写退役词原文。
- 一条规则只写一处；不为补删除留下的空加规格文字；不留旧名别名 skill。
- SKILL.md ≤500 行、正文 ≤24000 字节。
- 改 `*.py` 后跑 `bash scripts/check-python.sh`；改 `adapters/` 或 `skills/shared/scripts/checks/` 后跑 `bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh` 与各 `adapters/<client>/test.*`。
- 提交 Conventional Commits，末尾 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`；不 push。
- 验证命令的改前输出对不上设计稿时，停下报告，不凑数。

## Review Focus

1. 搬家文件（feature 正文、code-quality / testing 正文）的相对链接和 `#锚点` 断掉——每段跑设计稿「一次性链接检查」，期望 0 处。
2. 用户手里的旧 `.health-baseline.yml` 被新读取器判坏，导致每次开会话报历史死链——段 1 保留旧格式正向用例（设计稿 1.4 测试表）。
3. 台账部分卡读坏、未迁移项目、无任务卡时 SessionStart 误报进度——段 1 进度测试 1–8（设计稿 1.2）。
4. 退役名写回现役文件——每段往 `skill/retired-term` 加词条，`health-lint --skills-dir skills` 保持 0/0。
5. linked worktree 里 bugfix 直接 `backlog park` 被拒——段 4 按设计稿 4.2 收窄条件。

---

### Task 1: 段 1——onboard 并入 agent-memory；删 00-context 与 devdocs-state；SessionStart 注入进度与遗留提示

**Files:** 见设计稿 §1.4 改动清单（删 3、改约 40）；代码在 `skills/shared/scripts/keellib/{tasks,events,gates}.py`、`skills/pipeline/scripts/health-lint.py`、`skills/shared/scripts/checks/devdocs-layout`，测试在 `skills/shared/scripts/tests/`、`test-checks.sh`、`adapters/*/test.*`。

**Interfaces:**
- Produces: `tasks.progress_line(project) -> str`（空串表示不输出）；`events._legacy_line(root) -> str`；`events.LEGACY` 常量。签名与输出格式按设计稿 §1.2、§1.3。

- [ ] 写设计稿 §1.2 进度测试与 §1.3 遗留文件测试，运行确认失败。
- [ ] 实现 `progress_line`、`_legacy_line` 并接入 `session_start`，测试通过。
- [ ] 按 §1.4 删除 state 检查、载体登记、模板与 onboard，改引用、搬编号推导命令、改 close 收尾步。
- [ ] 跑 §1.5 验证全部命令，改后期望对上。
- [ ] 升版本 3.13.0、constraints v29；跑 Global Constraints 列出的全部检查。
- [ ] 提交；Codex 审实际 diff 至 PASS。

### Task 2: 段 2——feature 并入 pipeline

**Files:** 见设计稿 §2.1 落点、§2.2 改动清单（搬 3、改约 22）。

**Interfaces:**
- Consumes: Task 1 已删 onboard；pipeline close 行已改。
- Produces: `skills/pipeline/references/feature-flow.md`、`full-mode-steps.md`、`templates/feature-log-template.md`。

- [ ] 按 §2.2 搬文件、按出链重算表改链接、改全仓 `/feature` 引用、合并 frontmatter。
- [ ] 跑 §2.3 验证与链接检查。
- [ ] 升版本 3.14.0、constraints v30；跑全部检查。
- [ ] 提交；Codex 审实际 diff 至 PASS。

### Task 3: 段 3——code-quality 统一规范入口

**Files:** 见设计稿 §3.1 结构、§3.2 去留清单、§3.3 改动清单（删 16、搬 7、新建 3、改约 22）。

**Interfaces:**
- Produces: `skills/code-quality/references/{code,testing,documentation}.md`、`references/testing/{unit,integration,e2e,branch-coverage,mutation}.md`。

- [ ] 按 §3.3 拆分正文、搬保留文件、删 testing-guide 与 doc-organization、改双向链接、mutation 配置去固定阈值、refactor 三处阈值迁移。
- [ ] 跑 §3.4 验证与链接检查（含 thresholds 字段 10→0）。
- [ ] 升版本 3.15.0；跑全部检查。
- [ ] 提交；Codex 审实际 diff 至 PASS。

### Task 4: 段 4——bugfix、refactor 引用 card-flow；剩余精简项

**Files:** 见设计稿 §4.1、§4.2（新建 1、改约 14）。

- [ ] 按 §4.1 改 card-flow 共用方与简单流程节（含提交登记），bugfix Step 7 / 完成清单与 refactor 改引用。
- [ ] 按 §4.2 做 S-02、S-03、S-04、S-05、S-06、S-10、S-11、P3-15；FUTURE 改一态并同步 board / backlog。
- [ ] 跑 §4.3 验证。
- [ ] 升版本 3.16.0、constraints v31；跑全部检查。
- [ ] 提交；Codex 审实际 diff 至 PASS。

### Task 5: 收尾

- [ ] 设计稿状态改「已实施」；快进合入 main；更新记忆。不 push。
