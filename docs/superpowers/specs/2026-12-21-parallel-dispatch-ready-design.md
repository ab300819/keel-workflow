# 并行派单：用工具列出可开工的卡（设计稿）

> 状态：已实施（本分支 5fd6299..0633c24，未升插件版本）。基点 main `cb40eef`（3.6.0）。用户 2026-12-21 选方案 B（按推荐）。

## 1. 为什么做

用户原话：「看能否并行化开发」。

3.3.0 的并行工作区和 3.6.0 的完成门已经管住了三件事：worktree 里写不了台账；卡没合入标不了完成；登记了提交的卡都要查是否已合入（`donegate.py:146`）。离「多张卡由多个会话或子代理同时开发」还差的是**派单前判断哪些卡能同时开工**。这个判据现在只写在 `dev-workflow/SKILL.md:72` 的文字里，由模型对照 `task list --fields id,status,depends_on` 的输出自己推，属于流程层留了裁量。

## 2. 五个问题归谁

| 问题 | 归谁 | 本稿是否改 |
|---|---|---|
| 台账写入 | 工具：`keel/worktree` 拒写；写权按 `ledger/state-writers` | 不改 |
| 完成门 | 工具：`donegate.py`，含合入检查 | 不改 |
| 卡片依赖：哪些卡能同时开工 | 改由工具判：`task list --ready` | **改** |
| 合并顺序 | 只派依赖已解开的卡，所以按交卡先后合并即可，不另定顺序 | 写一句 |
| 文件冲突 | 不提前预测；合并时由 git 报冲突，解完在集成分支跑测试（现有 `parallel/merge`） | 写一句 |

## 3. 方案

| 方案 | 做法 | 结论 |
|---|---|---|
| A | 只修文字：删悬空的 `assignee`，补派单说明 | 判据仍靠模型推 |
| **B（选定）** | A + `task list --ready` | 判据收进工具，规格只引用 |
| B+ | B + 11-20 稿的 `assignee` / `branch` / `verified_by` | 不做：前两个与 `git worktree list` 重复、要人维护会过期；第三个已被 3.6.0 的异种模型外审取代；11-20 稿 §7 的前提（真实项目迁到 3.x 并观察一轮）未满足 |

否掉的：文件冲突预检（「涉及文件」是文字描述，准确度低，git 合并本来就报冲突）；keel 内置调度、锁、领卡。

## 4. 设计

### 4.1 `task list --ready`（keel 工具参数，agent 调用，用户不敲）

- 列出 `status=待开发`、且 `depends_on` 每一项的状态都是 `已完成` / `已归档` / `review_pending` 的卡。无依赖的待开发卡也列出。
- `review_pending` 算解开：与 `SKILL.md:72` 现行判据一致（同组的卡要等组齐才审，只认已完成会互相卡死）；合入由完成门在转 `review_pending` 时已查过。
- 可与 `--fields` 组合；`--status` 与 `--ready` 同时给时报错（参数错误，退出码 2）。
- 末尾的覆盖情况行照旧。

### 4.2 规格改动（规则只写一处）

| 文件 | 改什么 |
|---|---|
| `skills/shared/constraints.md` `keel/read` | 列出 `--ready` 及其判据（唯一文字真源，判定细节以工具为准） |
| `skills/shared/constraints.md` § 并行工作区 | 新增 `parallel/dispatch`：同时派的卡取 `task list --ready` 的结果；合并顺序按交卡先后；文件冲突由合并暴露，按 `parallel/merge` 处理。`parallel/place` 补「分支名带卡号」，谁在做哪张卡用 `git worktree list` 查 |
| `skills/shared/constraints.md` 头部 | `spec_version` v22 → v23（新增协议条目） |
| `skills/dev-workflow/references/executor-mode.md:9` | 删「任务的 `assignee` 即执行者名」（字段不存在） |
| `skills/dev-workflow/SKILL.md:72` **需协调** | 「依赖是否解开」改为引用 `task list --ready` 的判据；保留本 skill 自己的动作（依赖待开发先做依赖、进行中停下）。改 1 行 |
| `docs/workflows.md` § 多会话派单 | 加一句：派单会话用 `--ready` 选可同时派的卡 |

不改 `plugin.json` 版本号（由协调会话统一升）。

## 5. 验收

- 单元测试：无依赖 → 列出；依赖为 已完成 / 已归档 / review_pending → 列出；依赖为 待开发 / 进行中 → 不列；本身非待开发 → 不列；与 `--fields` 组合输出所选列；与 `--status` 同给 → 退出码 2。
- `bash scripts/check-python.sh` 全过；`git diff --check` 干净；grep 确认 `assignee` 在 skills/ 下已无引用。
- 未能验证：真实项目里多会话并行派单。

## 6. 风险

- `SKILL.md:72` 由开发流程会话维护，本稿只动 1 行；合并时若对方也改了该行，以「引用 `--ready`」为准手工合。
- `spec_version` 若其他会话同时升到 v23，合并时顺延编号。
- 免测且没登记提交的卡转 `review_pending` 时完成门不查合入；并行时执行者总会交回提交号，影响小，本稿不处理。
