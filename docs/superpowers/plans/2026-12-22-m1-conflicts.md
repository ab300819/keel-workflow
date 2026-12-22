# M1 消除打架 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 按设计稿修掉规则互相打架与规格失实，只改文字。

**Architecture:** 逐条按设计稿改动表落地；规则收回单一真源，其余位置改链接。

**Tech Stack:** Markdown 规格。

**Spec:** `docs/superpowers/specs/2026-12-22-m1-conflicts-design.md`（逐行改法以它为准，本计划不复述）

## Global Constraints

- 插件版本 3.12.0（`.claude-plugin/plugin.json`、根 `plugin.json`）；constraints `spec_version` v28 + notes。
- 只改文字，不改代码、不新增工具；不 push。

## Review Focus

1. 改成链接后原位置残留旧说法（设计稿验证节 grep 逐条跑）。
2. 新增或移动的锚点链接目标标题存在（验证节对照表逐项核）。
3. SKILL.md ≤500 行、正文 ≤24000 字节。
4. 搬进 requirements 的规则保留原适用场景（评审回写 vs 需求变更）。
5. sync 归档整段移出 01 的例外保留。

---

### Task 1: 按改动表逐条修改
- [ ] 按设计稿改动表各节逐条落地。
- [ ] 跑验证节全部 grep，预期值对上。

### Task 2: 版本与检查
- [ ] 升版本与 spec_version。
- [ ] `git diff --check`、`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`、`bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh`、SKILL.md 体积。

### Task 3: 审查与合入
- [ ] 提交；Codex 对照实际 diff 审查至 PASS；快进合入 main。
