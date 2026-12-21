# 并行派单 `--ready` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `keel task list --ready` 列出可同时开工的卡，规格改为引用它。

**Architecture:** `tasks.list_lines` 加 `ready` 参数做筛选；`keel.py` 加 `--ready`，与 `--status` 互斥。规格只在 `constraints.md` `keel/read` 写判据，别处引用。

**Tech Stack:** Python ≥ 3.9 标准库，unittest。

**Spec:** `docs/superpowers/specs/2026-12-21-parallel-dispatch-ready-design.md`

## Global Constraints

- 不升 `plugin.json` 版本；`spec_version` v22 → v23。
- 规则只写一处：判据真源 = `constraints.md` `keel/read` + 工具。
- `dev-workflow/SKILL.md` 只改第 72 行一处（需协调）。

## Review Focus

- 依赖里有已归档的卡 → 算解开（测试覆盖）。
- 依赖既有已完成又有进行中 → 不列（测试覆盖：任一未解开即不列）。
- `--ready --fields id` → 只输出所选列，末尾覆盖行照旧（测试覆盖）。

---

### Task 1: `task list --ready`

**Files:**
- Modify: `skills/shared/scripts/keellib/tasks.py`（`list_lines`）
- Modify: `skills/shared/scripts/keel.py`（`list` 子解析器与分发）
- Test: `skills/shared/scripts/tests/test_tasks.py`

**Interfaces:**
- Produces: `tasks.READY_DEP_STATES = ("review_pending", "已完成", "已归档")`；`list_lines(project, status, fields, ready: bool = False) -> list[str]`

- [ ] **Step 1: 写失败测试** `test_list_ready`：直接写任务文件 seed——T-1 待开发无依赖；T-2 待开发，依赖 T-3(已完成)、T-4(已归档)；T-5 待开发，依赖 T-6(review_pending，带 batch/due/pending_reason)；T-7 待开发，依赖 T-1(待开发)；T-8 待开发，依赖 T-3 与 T-9(进行中)。断言 `task list --ready --fields id` 去掉末行 == `["T-1", "T-2", "T-5"]`，末行仍含「扫描」。`test_list_ready_conflicts_status`：`--ready --status 待开发` 退出码 2。
- [ ] **Step 2: 运行** `python3 skills/shared/scripts/keel.py --self-test` → 新测试 FAIL。
- [ ] **Step 3: 实现**：`list_lines` 在 `ready` 时只保留 `status == 待开发` 且 `all(tasks.get(d, {}).get("status") in READY_DEP_STATES for d in depends_on)`；`keel.py` 加 `--ready`（store_true），与 `--status` 同给抛 `KeelError(..., 2)`。
- [ ] **Step 4: 运行** `bash scripts/check-python.sh` → `check-python OK`。
- [ ] **Step 5: Commit** `feat(keel): task list --ready 列出依赖已解开的待开发卡`

### Task 2: 规格引用

**Files:**
- Modify: `skills/shared/constraints.md`（头部 spec_version、`keel/read`、§ 并行工作区 `parallel/place` 与新增 `parallel/dispatch`）
- Modify: `skills/dev-workflow/references/executor-mode.md:9`
- Modify: `skills/dev-workflow/SKILL.md:72`（需协调）
- Modify: `docs/workflows.md` § 多会话派单

- [ ] **Step 1: 按设计稿 §4.2 逐行改**。
- [ ] **Step 2: 验证**：`git diff --check` 干净；`grep -rn assignee skills/` 无输出；`grep -rn "ready" skills/shared/constraints.md skills/dev-workflow/SKILL.md docs/workflows.md` 各有引用、判据全文只在 `keel/read`；`bash skills/shared/scripts/checks/test-checks.sh` 通过；`python3 skills/pipeline/scripts/health-lint.py` 对本仓无新增死链（若可对仓运行）。
- [ ] **Step 3: Commit** `docs(parallel): 派单取 task list --ready，删悬空的 assignee，spec v23`
