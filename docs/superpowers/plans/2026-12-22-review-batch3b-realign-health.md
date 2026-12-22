# 3b 健康回扫收敛 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 按设计稿删健康回扫报告文件与总分，把路由健康探针并入 `devdocs-layout` hook。

**Architecture:** 规格改文字（A、C 节）；hook 改 bash 并加 test-checks 用例（B 节）；判定全部复用 `health-lint.py`。

**Tech Stack:** Markdown 规格、bash、Python 3 ≥ 3.9（health-lint）。

**Spec:** `docs/superpowers/specs/2026-12-22-review-batch3b-realign-health-design.md`（逐行改法以它为准，本计划不复述）

## Global Constraints

- 插件版本 3.11.0（`.claude-plugin/plugin.json`、根 `plugin.json`）；constraints `spec_version: shared-constraints.v27`。
- hook ⛔ 不在 shell 里复刻阈值；只统计 `state/total-size-cap`、`state/line-length-cap` 两个确切 rule。
- 不 push。

## Review Focus

1. baseline 存在但损坏/读取时消失 → 回退全量并提示「baseline 不可读」，不静默（Task 1 用例③）。
2. 有 baseline、体积被过滤时，存量超长行仍提示（Task 1 用例②）。
3. 布局清单加载失败等其他退出码 3 → 行为与改前一致（Task 1 保留原 `|| true` 路径）。
4. 合规项目（无违规）→ 仍静默（现有用例）。
5. 存量项目仍有旧 `.health-report.md` → 不被当成编号来源（health-lint.py 排除逻辑不动）。

---

### Task 1: hook 承担路由健康探针

**Files:** Modify `skills/shared/scripts/checks/devdocs-layout`；Test `skills/shared/scripts/checks/test-checks.sh`

- [ ] 写用例①②③（设计稿 B 节），跑 `bash skills/shared/scripts/checks/test-checks.sh`，预期新用例 FAIL。
- [ ] 改 hook：baseline 存在则 `--since-baseline`；退出码 3 且 stderr 有行以 `health/baseline-corrupt:` / `health/baseline-missing:` 开头 → 不带参数重跑并加提示；计数加两条 state rule；头注释按设计稿。
- [ ] 跑 test-checks，全过。

### Task 2: 规格改文字

**Files:** 设计稿 A、B（除 hook）、C 节列出的全部文件:行；`skills/pipeline/scripts/health-lint.py:570-571` 注释。

- [ ] 逐条按设计稿改。
- [ ] grep 残留（设计稿「验证」节清单）为空，豁免项除外。

### Task 3: 版本与全量检查

- [ ] 升 3.11.0、constraints v27 + notes。
- [ ] 跑 `bash scripts/check-python.sh`、`bash scripts/check-adapters.sh`、test-checks、`adapters/{claude,codex,agy}/test.sh`、`node adapters/opencode/test.mjs`、`node adapters/pi/test.mjs`、`git diff --check`、`health-lint.py --skills-dir skills`。
- [ ] 提交；Codex 对照实际 diff 审查至 PASS；快进合入 main。
