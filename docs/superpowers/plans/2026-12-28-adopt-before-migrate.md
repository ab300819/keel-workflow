# 先接入、后迁移 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 旧项目用 `keel init --legacy` 一条命令接入，新需求马上受检查约束；旧内容原样留在 `docs/legacy/devdocs/`，以后按需分次搬。

**Architecture:** 接入复用项目级迁移的检查、改号和失败还原，只把「删除旧文件」换成「挪走」。事后搬项目级内容时，从 `migrated_from` 那个提交读旧文档，写入走需求级迁移那条「只新增记录」的路。两处提示都加在现有的提示位置。

**Tech Stack:** Python ≥ 3.9，只用标准库；unittest；真实 git 与真实钩子的夹具。

**Spec:** [2026-12-28-adopt-before-migrate-design.md](../specs/2026-12-28-adopt-before-migrate-design.md)

## Global Constraints

- 目标版本 4.3.0，`.claude-plugin/plugin.json` 与根 `plugin.json` 同步升。
- 旧文档位置固定为 `docs/legacy/devdocs/`；`meta.json` 只有接入时才写 `legacy` 键，其他项目的配置内容不变。
- 留在原处的只有 `00-baseline.md`、`patterns/`、`archive/`、`audit/migration-v3*.md`。
- 已完整迁移的项目和新项目行为不变；`adapters/` 不改；没有 `legacy` 的已迁移项目再跑项目级迁移仍被拒绝。
- `docs/legacy/` 由用户决定何时删，工具不删。
- 不改动 atmosphere 与 71294/ai-code 原项目，验收只用临时克隆。
- 实施期间不提交、不推送；全部检查通过后另问用户。

## 设计稿之外的决定

设计稿没写到，但不定下来就会出错。请审计划时一并看：

1. **当前分支有主分支没有的提交时，拒绝接入。** `migrated_from` 若只在短分支上，压缩合并后会被 git 回收，旧内容就再也搬不进来，正是设计稿写的失败情形。
2. **上次搬完没把编号映射抄进 `00-retrofit-report.md`，就拒绝出新草稿。** 工具靠这张表判断哪些搬过，漏抄会重复登记，而重复的短名只会自动加 `-2`，不报错。
3. **决策正文和暂缓项详情从 `migrated_from` 提交复制，不读 `docs/legacy/`。** 两处内容相同，读提交的话，用户删掉 `docs/legacy/` 后仍能搬。
4. **项目还没有 `workspace:` 声明时不登记接管提交**，输出里给出补登命令。仓名要按声明核对，工具不猜。

## Review Focus

1. 旧文档里有图片、可执行文件、CRLF 文本：挪动后字节和文件权限都不变。（Task 1）
2. 接入后没提交就反悔：执行输出里的还原命令，工作区和暂存区回到接入前，还能再次接入。（Task 1）
3. 同一篇决策正文被拆成两条记录、分两次搬：第二次沿用已复制的文件，不覆盖用户改过的内容。（Task 2）
4. 用户已删掉 `docs/legacy/`：会话开始不再提示去那里查，事后搬移照常可用。（Task 2、3）
5. 没有旧文档的新项目误用 `--legacy`，或对已接入的项目再执行一次：报错说明原因，不改任何文件。（Task 1）

## File Structure

| 文件 | 职责 |
|---|---|
| `skills/shared/scripts/keellib/migrate.py` | `adopt()`、挪动与还原、项目级迁移的事后模式 |
| `skills/shared/scripts/keellib/store.py` | `LEGACY_REL`、`init_records` 的 `legacy` 参数、`MIGRATE_HINT` |
| `skills/shared/scripts/keel.py` | `init --legacy` 参数与分派 |
| `skills/shared/scripts/keellib/install.py`、`events.py` | 两处会话开始提示 |
| `skills/shared/scripts/tests/test_migrate.py`、`test_events.py` | 测试 |
| `skills/retrofit/`、`skills/pipeline/references/realign.md`、`README.md` | 两条路的说明 |

以下命令都在 `skills/shared/scripts/` 下执行，另有说明的除外。单测命令：`python3 -m unittest discover -s tests -p test_migrate.py -k <名字>`。

---

### Task 1: `keel init --legacy`

**Files:**
- Modify: `keellib/migrate.py`（`_check_project_stage` 之后、`_gates`/`_rewrite` 附近）、`keellib/store.py:464-484`、`keel.py:59-71`、`keel.py:219`、`keel.py:405`
- Test: `tests/test_migrate.py`

**Interfaces:**
- Produces:
  - `store.LEGACY_REL = "docs/legacy/devdocs"`
  - `store.init_records(..., migrated_from: str | None = None, legacy: str | None = None) -> None`，`legacy` 有值才写入该键
  - `migrate.adopt(project: Project, main: str | None, code_main: dict[str, str], adoption: dict[str, str]) -> list[str]`，返回要打印的行
  - 测试辅助 `MigrateTest.adopted(self, name: str) -> str`：接入、提交、合入 main 并停在 main，返回接入前的提交

- [ ] **Step 1: 写失败的测试**

先在 `load()` 之后往 main 补这些文件并提交，再开短分支：`00-baseline.md`（含 `BUG-001`）、`patterns/retry.md`（含 `T-01`）、`img/a.png`（非 UTF-8 字节）、`run.sh`（可执行）、`crlf.md`（CRLF 换行），以及 `docs/devdocs/` 外一个提到 `docs/devdocs/02-system-design.md` 的 `NOTES.md`。

| 测试 | 断言 |
|---|---|
| `test_adopt_moves_bytes_and_modes` | 接入前后 `git ls-files -s` 的（模式, sha）按「去掉目录前缀」逐个相等，数量相同；留在原处的四类仍在原路径；archive 与 migration-v3 字节不变；`git status --porcelain` 全是已暂存；HEAD 没变 |
| `test_adopt_meta` | `meta["migrated_from"] == 接入前 HEAD`；`meta["legacy"] == "docs/legacy/devdocs"`；旧 `state/gates.json` 里有效的档位出现在 `gates.GATES_REL` |
| `test_adopt_output` | 输出含「还没有提交」、`NOTES.md`、改过旧文档的分支名 `feat/x`；不含没改过旧文档的分支名 |
| `test_adopt_old_ids_quoted` | 基线里是 `` `BUG-001` ``，经验里是 `` `T-01` ``；`doc check` 的拦截项里没有这两个编号 |
| `test_adopt_then_gates_work` | `adopted()` 后开需求、登记卡；没有测试提交时 `task set … --status 已完成` 被拒；手改卡后 `git commit` 被钩子拒绝 |
| `test_adopt_adoption` | 声明为 inline 时 `meta["adoption"]` 恰有一项，值是接入前 HEAD；没有声明时为 `{}`，且输出含 `init --adoption` |
| `test_adopt_refused_unchanged` | 逐项 subTest，每项前后 `snapshot()` 相等：在 main 上；工作区有改动；有进行中的合并；旧文档被忽略；`docs/legacy/devdocs/` 已存在；短分支上有 main 没有的提交；没有旧文档；已接入过 |
| `test_adopt_failure_restores` | 分别让 `os.rename` 第 3 次调用、`store.write_atomic` 写 meta 时、`req._stage` 抛 `OSError`，每次 `snapshot()` 与执行前相等、`docs/legacy` 不存在；之后不打补丁再执行成功 |
| `test_adopt_undo_then_again` | 执行输出里反引号中的还原命令后 `snapshot()` 等于接入前；再次接入成功 |

- [ ] **Step 2: 运行，确认失败**

Run: `python3 -m unittest discover -s tests -p test_migrate.py -k test_adopt`
Expected: 全部 FAIL 或 ERROR，原因是不认识 `--legacy`

- [ ] **Step 3: 实现**

`store.py`：加常量和 `legacy` 参数。

`keel.py`：`init` 加 `--legacy`（`action="store_true"`）。给了就在 `require_not_old()` 之前转 `migrate.adopt`；`--main`、`--code-main`、`--adoption` 照常解析后传入。

`migrate.py` 的 `adopt` 依次做：
1. `project.guarded()` 时拒绝；`project.old_files()` 为空时拒绝，提示直接 `keel init`。
2. 分支检查沿用 `_check_project_stage` 里的那几句；主分支取 `main or store._default_main(project)`；HEAD 不是任何一个 `store.main_refs(project, main)` 的祖先时拒绝，提示先把提交合入主分支。
3. 持 `project.lock()`，用 `_plan(project)` 分出要挪的（四类以外的全部已跟踪文件）和要改号的（`plan.rewrite` 中的基线与经验），组成 `Plan(要挪的, 要改号的, [], [])` 交给 `_check_ready`；`docs/legacy/devdocs` 已存在时拒绝。
4. 挪动前收集两份清单：`git grep -lIF docs/devdocs -- . ':!docs/devdocs'`；`git for-each-ref --no-merged HEAD refs/heads refs/remotes` 中 `git diff --quiet HEAD...<ref> -- docs/devdocs` 有差异的分支。
5. 接管提交：`adoption` 有给的用给的。没给时，inline 用主检出目录名登记本仓 HEAD；shell、linked 对声明里每个仓调 `req.adoption(project, ["<仓名>=HEAD"])`，解析不到就照它的报错拒绝；没有声明则不登记。
6. 在 `_moved` 里调用 `_rewrite(project, 要改号的, {}, kept, write)`，`write` 用 `req._write_and_stage` 写 `meta.json`、门禁配置并暂存改过号的文件。

`_moved(project: Project, rels: list[str]) -> Iterator[None]`（`@contextmanager`）的做法有讲究，照此写：
- 进入：先用一条 `git update-index -z --index-info` 改暂存区，新路径沿用 `git ls-files -s` 给的模式和 sha，不重新 `hash-object`（否则丢执行位，换行转换也会改内容）；再逐个 `os.rename`；manifest 里给这些旧路径记 `store.DELETED`，否则提交时会被当成手删台账。最后删空目录。
- 异常退出（含 `KeyboardInterrupt`）：按已完成的部分逆序 `rename` 回去，`git reset -q --` 这些新旧路径，还原 manifest，删掉新建的空目录，再抛出。

返回行按设计稿 §3 的示意，末尾加还原命令：`git restore --source=HEAD --staged --worktree -- docs/devdocs docs/legacy/devdocs`。

- [ ] **Step 4: 运行，确认通过**

Run: `python3 -m unittest discover -s tests -p test_migrate.py`
Expected: OK，原有测试也全过

---

### Task 2: 接入之后再搬缺陷、决策、暂缓项

**Files:**
- Modify: `keellib/migrate.py` 的 `_check_project_stage`、`draft`、`_draft_report`、`_convert`、`_preset_errors`、`apply`、`_apply_requirement`
- Test: `tests/test_migrate.py`

**Interfaces:**
- Consumes: Task 1 的 `meta["legacy"]`、`meta["migrated_from"]`、`MigrateTest.adopted`
- Produces:
  - `_late(project: Project) -> bool`：`is_managed()` 且配置里有 `legacy`
  - `_convert(project, d, old: Container[str] = ())`、`_preset_errors(project, kind, preset, migrated, old: Container[str] = ())`；`old` 是旧提交里可复制的路径，`body`、`detail` 指向它们也算存在
  - `_apply_requirement` 改名 `_apply_new(project: Project, d: dict[str, Any], late: bool) -> list[str]`，两种「只新增」的写入合用

- [ ] **Step 1: 写失败的测试**

用 `handwritten-files`（有 `adr/`、`backlog/` 正文）和 `ledger-v3`。

| 测试 | 断言 |
|---|---|
| `test_late_two_batches` | 接入后先新建一条 BUG 和一条 ADR；第一次只搬一条，抄映射表、提交；第二次草稿的 `old_id` 不含已搬的，`known` 含它；搬完后记录总数等于新建加搬入，编号无重复；每次 `--apply` 前已存在的文件字节都不变；两次都能通过钩子提交 |
| `test_late_copies_body` | ADR 的 `body` 指向 `docs/devdocs/adr/ADR-001-local-queue.md`，文件存在，内容等于 `renumber(旧文, 映射)`；暂缓项的 `detail` 同理；`docs/legacy/` 下的原件不变 |
| `test_late_shared_body_kept` | 同一正文拆成两条、分两次搬，中间改过复制出来的文件：第二次后改动还在 |
| `test_late_without_legacy_dir` | 删掉 `docs/legacy/` 并提交后，草稿和写入照常 |
| `test_late_refuses_uncopied_mapping` | 第一次 `--apply` 后不抄映射表，再 `--draft` 被拒，报错含 `00-retrofit-report.md`；抄好后成功 |
| `test_late_failure_leaves_nothing` | 写第 2 条记录时抛 `OSError`：没有新记录、没有复制出来的正文，草稿还在，再执行成功 |
| `test_late_card_refs_moved_bug` | 先搬 `ledger-v3` 的一条旧缺陷并合入，再开需求分支 `--draft --from <migrated_from>`，给一张旧卡的 `refs` 加旧缺陷编号；写入后该卡 `refs` 含新 BUG 编号 |
| `test_migrated_project_still_refused` | `project_stage()` 之后 `migrate --draft` 仍报「已经是新格式」 |

- [ ] **Step 2: 运行，确认失败**

Run: `python3 -m unittest discover -s tests -p test_migrate.py -k test_late`
Expected: FAIL，报「项目级内容已经是新格式，不用再迁」

- [ ] **Step 3: 实现**

- `_check_project_stage`：`_late` 时跳过「已经是新格式」，仍要求不在主分支。
- `draft`：`_late` 且没给 `--from` 时，`commit` 取 `migrated_from`；不调 `_check_ready`；草稿写 `known=_known(project)`，去掉 `old_id` 已在其中的条目。`.keel/migration-draft.applied.json` 是同一来源的项目级草稿，而其中有 `old_id` 不在 `known` 里时拒绝，报错写明两种处理：抄映射表，或（那次写入已撤掉）移走该文件。
- `_draft_report`：事后模式不列「apply 会删除」等四节；要人判断的提示改按 `texts` 的路径判断。
- `apply`：项目级且 `_late` 时走 `_apply_new(late=True)`，与需求级只差三处：`write_session(requirement=False)` 且不核对需求分支；复制的是条目 `body`、`detail` 引用、当前还不存在的文件，写到 `docs/devdocs/` 下原相对路径，失败时用 `store.withdraw` 撤掉；下一步指向「先接入、后迁移」一节。

- [ ] **Step 4: 运行，确认通过**

Run: `python3 -m unittest discover -s tests -p test_migrate.py`
Expected: OK

---

### Task 3: 提示

**Files:**
- Modify: `keellib/store.py:42`（`MIGRATE_HINT`）、`keellib/install.py:57`（`UNMIGRATED`）、`keellib/events.py`（`session_start` 的 `checks` 循环）
- Test: `tests/test_events.py`、`tests/test_migrate.py`

**Interfaces:**
- Consumes: `store.LEGACY_REL`、配置的 `legacy` 键
- Produces: `events._old_docs_line(project: Project) -> str`

- [ ] **Step 1: 写失败的测试**

- `test_unmigrated_offers_both`：没迁移的项目，会话开始提示和 `keel init` 的报错都含 `keel migrate --draft`、`keel init --legacy` 和「由用户选」。
- `test_old_docs_line`：配置有 `legacy` 且目录在，会话开始含「旧文档在 docs/legacy/devdocs/，其中的决策和缺陷不受 keel 检查；做相关改动前先查阅」；目录删掉后没有这行；没有 `legacy` 的项目没有这行。

- [ ] **Step 2: 运行，确认失败**

Run: `python3 -m unittest discover -s tests -p test_events.py -k old_docs`，再对 `test_migrate.py` 跑 `-k offers_both`
Expected: FAIL

- [ ] **Step 3: 实现**

两处现有文案把「经同意后从 `keel migrate --draft` 开始」改为：「两条路，由用户选：完整迁移，从 `keel migrate --draft` 开始；先接入、旧内容以后再搬，在短分支上执行 `keel init --legacy`」。`_old_docs_line` 加进 `(_hook_line, _leak_line, _records_line)` 那个循环。

- [ ] **Step 4: 运行，确认通过**

Run: `python3 -m unittest discover -s tests -p 'test_[em]*.py'`
Expected: OK

---

### Task 4: 文档、版本与验收

**Files:**
- Modify: `skills/retrofit/references/version-migration.md`、`skills/retrofit/SKILL.md`（「版本迁移场景」的选项、「版本迁移流程」要点）、`skills/pipeline/references/realign.md`（「台账迁移」）、`README.md`（「没迁移之前」「怎么迁移」）、`.claude-plugin/plugin.json`、`plugin.json`

**Interfaces:**
- Consumes: Task 1–3 的命令、输出和「先接入、后迁移」这个节名

- [ ] **Step 1: 写文档**

- `version-migration.md` 是真源，加一节「先接入、后迁移」：何时选它（旧条目多、眼下只想让新需求受检查；仍在按旧文档推进的需求先收尾）；步骤（声明先合入主分支 → 短分支 → `init --legacy` → 核对提到旧路径的文件 → 提交合入 → 先搬仍有效的关键决策）；以后怎么搬（每次搬完把报告里的映射表整张替换进 `00-retrofit-report.md`，第一次先 `keel doc new retrofit-report`）；写明旧决策在搬之前不受检查。开头「分两个阶段」一句指向它。
- 其余三处各写一两句并链接过去，不复述步骤。`README.md` 里「暂时不想迁移，就先别升级插件」改为先接入的办法。
- 两个 `plugin.json` 升到 4.3.0。

- [ ] **Step 2: 全部检查**

在仓根执行，每条都要退出码 0：

```bash
bash scripts/check-python.sh
bash scripts/check-adapters.sh
bash skills/shared/scripts/checks/test-checks.sh
for c in agy claude codex; do bash adapters/$c/test.sh || echo "失败：$c"; done
for c in opencode pi; do node adapters/$c/test.mjs || echo "失败：$c"; done
git diff --check
```

- [ ] **Step 3: 用 atmosphere 的临时克隆走一遍**

克隆到临时目录，不带远端，不动原项目。依次：接入 → 提交合入 → 逐个比对旧文件的 sha 与数量 → 开需求、登记卡、没有测试提交时完成被拒 → 事后搬一条决策和一条缺陷 → `--from` 搬 T-52。记下挪动数、提到旧路径的文件数、耗时。用完删掉克隆，确认原项目 `git status` 与之前相同。

- [ ] **Step 4: 交付**

汇报差异、检查结果和克隆验收的数字，再单独问是否提交、是否推送。
