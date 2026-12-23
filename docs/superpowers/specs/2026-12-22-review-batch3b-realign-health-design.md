# 三方审查第三批 3b：健康回扫收敛

状态：已实施（3.11.0，constraints v27）· 2026-12-22 · Codex 设计三轮 + 实施两轮 PASS

后续：本稿 hook 里的两条状态文件探针随 [skill 合并](2026-12-22-skill-merge-design.md) 段 1 删除，其余改动不回滚。

## 为什么

三方审查在健康回扫一块查实 5 条问题（材料 `keel-review/p-p3.json` 3 条 + `p-g2-fix.json` 移来的 2 条）：

1. `constraints.md:263` 叫人用 health 的 `--no-report-file`，`health-lint.py` 没有这个参数，照做 argparse 报错。
2. 修复前要校验 `.health-report.md` 里的 `report_hash`（sha256），序列化方式没定义、没有工具算，只能模型手算；换会话或换模型就对不上，修复被 `health/report-stale` 卡死。
3. 健康分有两套：sync `health-scoring.md` 五项加权、健康回扫 `total_score` 三维加权，权重不同，两边都不拿分数做门控；sync 还写了「pass 阈值仍按前 4 项综合评分」，全仓没定义这个阈值。
4. 健康回扫修复的「改名」分支没有输入来源（清单无旧名→新名列）；`next_recommended.args` 混杂情形写成数组，与信封 args 为字符串冲突；`pipeline/references/realign.md:169` 写死「12 种续做信号」。
5. `realign-scope-health.md:297` 写死 `96 KiB`，阈值真源在 `gates.py`。

「6 套机制太多」审查判为设计取舍，不算缺陷；本批只收敛与上述问题直接相关的两处：报告文件，和 pipeline 路由时模型手工执行的健康探针。

## 用户已定

- 方向 3：修复前重扫、删报告文件（方案 2），并把路由健康探针并入会话启动 hook。
- 不动：`spec_version` + 各 skill 迁移矩阵、`.devdocs-realign-ack` 与一次性升级提示、Realign Log / `Realigned-From`、codebase-insight 的版本机制。

## 方案对比（已选 3）

| 方案 | 做法 | 不做更多的后果 / 代价 |
|---|---|---|
| 1 只改文字 | 悬空参数改指向 stdout；hash 校验改为「报告生成提交 = HEAD 且工作区干净」；删 sync 未定义阈值 | 报告文件与它的只读例外仍在；两套分数并存、可能互相矛盾 |
| 2 修复前重扫 | 修复时先重跑 health-lint，用最新结果；删报告文件、hash、过期错误码、报告载体例外、回扫总分 | 先扫描、换会话再修复时，人工决策项要重新问 |
| **3 = 2 + 探针并入 hook**（选定） | 另把 pipeline 路由时模型按规格手算的探针交给已有的 `devdocs-layout` 会话启动 hook | 要改 hook 脚本与测试；提示时机从「进 pipeline」变为「开会话」；OpenCode 无 session-start 注入通道，该端收不到（与现有布局提示同） |

## 依据（现状）

- `health-lint.py` 已实现探针要的全部判定：`state/total-size-cap`（10/40 KiB 两档）、`state/line-length-cap`（500 字符）、`--since-baseline` 的「增长 < 2 KiB 不报、但严重度升级照报」「line-length 不受 baseline 过滤」（`apply_baseline`，`health-lint-implementation.md:305-307`）。`baseline` 损坏时退出码 3。
- `checks/devdocs-layout` 每次会话启动已跑一遍 `health-lint.py --target`（实测 0.11–0.48s），只统计 `layout/*` 与 `health/dead-link`。
- 会话启动提示：Claude、Codex、Pi、agy 有注入通道；OpenCode 丢弃（`adapters/README.md` 已知漏口 5）。

## 改动

### A. 删报告文件，修复前重扫（`skills/pipeline/references/realign-scope-health.md`）

| 位置 | 改法 |
|---|---|
| :3、:19 | 「出报告」措辞改为「把报告呈给用户」 |
| :23-29 推/拉说明 | 「推」改为：会话启动 hook `devdocs-layout` 跑 health-lint，命中 [hook 的规则清单](#b-路由健康探针并入-hook)（`layout/*`、`health/dead-link`、`state/total-size-cap`、`state/line-length-cap`）时一行非阻塞提示（OpenCode 收不到）；删「探针不挂 ack」「二级强化：close…探针命中 blocker」两句。 |
| :62 范围表 | 保留 |
| :66 | 「严格零写入…由编排层处理」→「严格零写入、只修自动项由编排层处理」（删「允许相差的提交数」，它只服务报告过期校验） |
| § Dry-run「只读边界」:70-78 | 改为：dry-run 不写任何文件，报告直接呈给用户（含下文字段）。删 `.health-report.md` 与严格零写入分支（已无文件可写，自然零写入）。 |
| :99 步骤 5、:100 步骤 6 | 删「加权评分输出」；步骤 6 改为「向用户呈现报告 + 下一步建议」 |
| § Health Report 文件契约 :102-167 | 标题改「报告内容」；删 yaml 头的 `report_schema`、`repo_root`、`docs_root`、`generated_at`、`source_git_commit`、`generated_from_dirty_state`、`report_hash`、`total_score` 与各维 `score`；保留维度明细、`auto_fixable`、`manual_decisions`、`route_to_scope` 表。删字段规则里 `total_score` 一行；`manual_decisions` 规则改为「修复前必须问完」。 |
| § 评分契约 :169-179 | 整节删 |
| :190 | 保留（pending 决策须暂停问询） |
| § Apply 入口前置条件 :194-206 | 改为：1. 工作区洁净；2. 重跑 dry-run 同一套扫描，以本次结果为准（⛔ 不沿用早先扫描的结论）；3. `manual_decisions` 已问完：同一会话里已答、且本次重扫中对象、拟执行动作与目标都没变的沿用；新增或有变化的重新问；已消失的跳过。或用户明确只修 `auto_fixable`。删 `health/report-stale` 与其恢复方式。 |
| Phase 1 :212-217 | 按 #19：只留「归档移位」一种 `git mv`；删改名分支与「待清单扩列」说明；「改名必须同批更新引用」→「移位必须同批更新引用」；「只改名 + 归档移位」→「只做归档移位」 |
| 复查 :234-239 | 「比对 `total_score` 与各 rule 计数」→「比对各 rule 计数」；「post-apply 估算总分」→「修复后估算的计数」 |
| 输出契约 :248-272 | headline 改 `"health audit completed, blocker=<N> warning=<N>"`；删 `total_score`、`dimensions_scored`、`report_file`；`output_files` 删固定的报告文件条目：dry-run 与无改动的 apply 为 `[]`，有改动的 apply 列实际改动的文件 |
| :280 | args 改字符串 `"执行规范回扫补齐，之后执行文档健康回扫修复"`，删「数组形式」 |
| :297 | 「单文件 > 96 KiB」→「单文件超体积上限」 |
| § 幂等性 :303-304 | :303「同一报告二次 dry-run `total_score` 应一致（除非源文件变化）」→「源文件与扫描参数不变时，二次 dry-run 各 rule 计数一致」；:304「同一报告二次 apply 已修复项必须跳过」→「再次请求相同修复时以本次重扫为准，已消失的项不产生修改」 |

### B. 路由健康探针并入 hook

- `skills/shared/scripts/checks/devdocs-layout`：
  - 项目判定不变（有 `00-baseline.md` 或 `01-requirements.md`），见「不做」。
  - 有 `.claude/rules/.health-baseline.yml` 时加 `--since-baseline` 跑。退出码 3 且 stderr 有以 `health/baseline-corrupt:` 或 `health/baseline-missing:` 开头的行时，不带它重跑，提示里加「baseline 不可读，已按全量报告」——重跑零命中也单独输出这一句。其余错误（含其他退出码 3）维持现状：按已输出的 findings 计数，没有就静默。
  - 计数与文案只加两个确切的 rule：`state/total-size-cap`（「devdocs-state.md 过大」）、`state/line-length-cap`（「N 行超长」）。⛔ 不按 `state/` 前缀统计（脚本还会出 `state/forbidden-content`、`state/max-id-stale`，原探针不含）。
  - 判定沿用 health-lint，⛔ 不在 shell 里复刻阈值。
  - 头注释 :19-20「提示内容与手动发起文档健康回扫一致」→「无 baseline 时与手动全量扫描一致，有 baseline 时同 `--since-baseline`」，并注明它也承担原 pipeline 路由健康探针。
  - 有 baseline 时的实际语义（即 health-lint `apply_baseline`）：体积只在增长 ≥ 2 KiB 或升级到 blocker 时提示；超长行、`layout/*` 照报；baseline 里的存量死链不再提示。
- `skills/shared/scripts/checks/test-checks.sh`：加用例——① 无 baseline、state 有 600 字符单行 → 提示含超长；② state 含一条 600 字符行、总计 40000 字节时 `--baseline-init`，再增到 40500（未升级）→ 无体积提示、有超长提示；增到 41000（跨 40 KiB 升为 blocker）→ 有体积提示；③ baseline 损坏 → 提示含「baseline 不可读」。末行用例计数同步。
- `skills/pipeline/references/realign.md`：删「health drift 探针」整节（:216-259）与目录项；:169 删「12 种」。
- `skills/pipeline/SKILL.md`：:62 删「另按健康探针每次重评文档健康」，「两者均不阻塞」→「该提示不阻塞路由」；:26 close 行删「健康探针报阻塞级时建议全量检查文档」。
- `skills/pipeline/references/health-lint-implementation.md`：:80 删 `health/report-stale`、`health/manual-pending` 的指针；:218「不阻断 health 评分 < 60 直接挂掉，但要求用户回看」→「要求用户回看」；:307 删「（与 realign.md『有 baseline』行的三触发条件一致）」。
- `skills/pipeline/scripts/health-lint.py:570-571` 注释：删对 realign.md「有 baseline」行的指针与「baseline 不可读」触发条件（读取失败根本进不了该函数），只留「小幅增长不得压掉升至 blocker 的发现」。
- `adapters/README.md:50`：`devdocs-layout` 行改为「取 `layout/*`、`health/dead-link`、`state/total-size-cap`、`state/line-length-cap`；有 baseline 时按 `--since-baseline` 过滤」；:53「提示与手动发起文档健康回扫一致」同上句改法。

**我的取舍**：有 baseline 时整次扫描带 `--since-baseline`，死链提示也按 baseline 过滤（原 hook 不读 baseline，存量死链每次会话都提示）。理由：baseline 本就是用户主动建的「存量噪声抑制」，一次扫描、语义一致；代价是用户建过 baseline 后存量死链不再在会话开头提示，手动发起健康回扫时照常全报。

### C. 外围引用与只读例外

| 文件 | 改法 |
|---|---|
| `skills/shared/constraints.md:262-264` | 删「报告载体」子项；登记的例外只剩「工作区声明」一条，句式改单条。`spec_version` → v27，notes 加一行：「v27 = 三方审查 3b：健康回扫不再落报告文件，删报告载体例外」 |
| `skills/shared/devdocs-layout.md:74` | `.health-report.md` 行改「pipeline（已废弃：健康回扫不再落报告文件，存量文件可删）」，与 `.realign-plan.md` 行同式 |
| `skills/shared/devdocs-layout.md:7` | 历史教训句的举例删掉 `` `.health-report.md` / ``，其余不动 |
| `skills/verify/references/consistency.md:40、42` | :40「warning（不阻断文档对齐，如需阻断走健康检查评分）」→「warning（不阻断文档对齐）」；:42 去重规则行删 |
| `skills/agent-memory/templates/devdocs-state-template.md:162` | 「先扫描违规并输出 `.health-report.md`」→「先扫描违规并给出报告」 |
| `skills/sync/references/health-scoring.md:29` | 「不阻断 audit pass/fail（pass 阈值仍按前 4 项…不改变阈值判定）」→「不阻断 audit，只影响总分呈现」 |
| `skills/pipeline/scripts/health-lint.py:158/168` | 不动：继续排除存量 `.health-report.md`，免得旧文件被当成编号来源 |

### D. 版本

`.claude-plugin/plugin.json` 与根 `plugin.json` → 3.11.0；constraints v27。

## 不做

- sync 健康分保留（它是 sync 审计报告的呈现，不门控）；只删未定义阈值的一句。
- 一次性升级提示与 `.devdocs-realign-ack` 不动（没有查实缺陷）。
- 不给 health-lint 加 `--apply` 或报告文件参数。
- hook 的项目判定不扩大：有 `docs/devdocs/` 和 `devdocs-state.md`、但既无 `00-baseline.md` 也无 `01-requirements.md` 的项目，开会话时收不到 state 提示（原路由探针能提示）。这种项目按 pipeline 路由表还不算 keel 项目；扩大判定会连带对它们发布局提示，需另加分支。用户手动发起健康回扫时照常全报。

## 验证

- `bash scripts/check-python.sh`、`bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh`、各 `adapters/<client>/test.*`、`git diff --check`、`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills`。
- 实测 hook：即 test-checks.sh 新增的 ①–③。
- grep 残留（`skills/`、`adapters/`、`docs/architecture.md`、`README.md`）：`report_hash`、`report-stale`、`no-report-file`、`total_score`、`dimensions_scored`、`health drift`、`评分 < 60`、`.health-report.md`。`.health-report.md` 只允许 devdocs-layout.md 废弃行与 health-lint.py 排除逻辑；`docs/superpowers/` 下历史设计稿与计划不改、不计。
- SKILL.md 体积上限。
