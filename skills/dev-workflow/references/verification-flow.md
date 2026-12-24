# 组审查与 move 判定

审查组的定义见 [SKILL.md § 审查组](../SKILL.md#审查组)，档位决定的审查深度见 [constraints.md § review_profile 四档](../../shared/constraints.md#review_profile-四档)。本文只写组审查怎么做。

## 组审查

### 触发

- 驱动会话在某组齐备后立即发起：`.keel/bin/keel task groups` 中该组 `ready=true`（参审成员不含 `move` 卡，见 [§ move 档](#move-档)）。
- 用户经 verify（清审）发起时走同一套，见 [§ 集中清审](#集中清审)。

### 材料

```bash
mkdir -p docs/devdocs/audit/<组>
.keel/bin/keel task diff <组> > docs/devdocs/audit/<组>/review.diff
```

材料是 `task groups` / `task diff` 给出的成员登记提交（含 Commit T）的 `git show` 合集，按仓解析、去重。⛔ 不用工作区 diff（提交后为空），⛔ 不用 `task get --diff-range` 的连续区间（会混入夹在中间的别组提交）。`task diff` 报 sha 解析不到时按 [constraints.md § 完成门](../../shared/constraints.md#完成门工具检查) 的出路处理，⛔ 不因定位不到就判通过。

### 依据

| 组 | 对照 |
|---|---|
| F 组 | 该 F 的 AC、02 设计、用例；在当前代码上跑该 F 的验收测试。轻量入口的卡没有 02 和用例，看卡描述里的简短契约 |
| 只引用 BUG 的卡 | [缺陷卡的验收依据](../../bugfix/SKILL.md#缺陷记录)；修复卡另见 [§ 收敛](#收敛) |

### 谁审

1. **verify（运行与验收，验实现）**：AC 逐条证据与实现一致、测试覆盖 AC；UI 卡有设计稿时同一次调用里做 UI 对齐（[ui-quality-checklist.md](ui-quality-checklist.md)）。
2. **异种模型外审**（参审卡有 guarded / audit 卡时）：按 [adversarial-review 的 embedded-headless 模式](../../adversarial-review/references/external-reviewer-integration.md#embedded-headless-模式dev-workflow-组审查)选外审方，把材料文件和依据交给它；先看全局（结构、跨卡一致性、是否达成 F 目标），再看细节。结论落 `docs/devdocs/audit/<组>/external-review.yaml`，`ext_review_state` 由它派生。组内只有 fast 卡时不外审，`ext_review_state` 留空。

两方各自独立出结论，⛔ 不把 verify 的结论放进外审 brief。

### Blocker 判定

逐指标按上游表各自的谓词：代码质量 → [`/standards` 代码核心阈值表](../../standards/references/code.md#核心阈值表)（代码形状只到 Suggestion）；测试完备 → [`/standards` 测试核心阈值表](../../standards/references/testing.md#核心阈值表)。反馈分级元语义以 [`/standards` 反馈分级表](../../standards/SKILL.md#反馈分级) 为准。dev-workflow 私有判定：

| 情形 | 判定 |
|------|------|
| 安全漏洞 / 日志命中安全红线 / 注入·XSS·越权 | 🚫 Blocker（不分档） |
| 黑名单注释 / 命名，本组 diff 新增或修改 | 🚫 Blocker |
| 黑名单注释 / 命名，本组未触碰的存量；public API 缺契约注释 | 💡 Suggestion |
| 行为型 AC 无对应测试（带档 AC 按 [义务按档计算](../../shared/constraints.md#义务按档计算)） | 🚫 Blocker，不可用覆盖率达标抵消 |
| 核心逻辑无对应测试 | 🚫 Blocker |
| 有 Commit T 的卡：Commit T 混入实现、注错记录缺失或与测试对不上 | 🚫 Blocker（完成门查不到的部分在这里核对） |

### 收敛

- 只认组内、本 F 范围的问题；范围外发现 `backlog park --slug <短名> --note "<一句话>" --by dev-workflow`。
- Blocker → 驱动会话开修复卡（`task add`，`derived_from` 填原卡，档位不低于原卡），按 [做一张卡](../SKILL.md#做一张卡) 修。`refs` 引用受影响的 AC，说不清是哪条就引用原卡的 AC；缺陷确实不对应任何 AC，才按下面的「只引用 BUG 的修复卡」做。
- 复审：等 `task groups` 对原组重新报 `ready=true`，看修复卡的改动，并重跑原来失败的验收场景。
- **只引用 BUG 的修复卡**自成一组，没了结前工具让原组保持 `ready=false`，并列出在等哪张卡。登记、填根因与回归、了结的时机照 [bugfix § 缺陷记录](../../bugfix/SKILL.md#缺陷记录)，都由驱动会话写，派出去做卡的只交回内容。修复卡的组 `ready=true` 就审它，材料用 `task diff <修复卡编号>`；通过并了结后原组重新齐备，按上一条复审。
- 两种修复卡都算原组的一轮，第二轮仍有 Blocker → 停下交用户，⛔ 不自动循环。
- Suggestion：交互时列给用户；无人值守自动跳过并写进交付报告。

### 结果

| 情形（参审卡 = `task groups` / `task diff` 给出的成员） | 参审卡状态 | 报告 |
|---|---|---|
| 参审卡只有 fast 卡，verify 无 Blocker | 一起转 `已完成`，`ext_review_state` 留空 | 结论与材料路径 |
| verify 与外审都无 Blocker，外审为 `EXT_REVIEWED` | 一起转 `已完成`，写 `--ext-review-state EXT_REVIEWED` | 结论与材料路径 |
| verify 或外审有 Blocker | 保持 `review_pending`，开修复卡，修完复审（见 [§ 收敛](#收敛)） | Blocker 列表 |
| 外审 `EXT_BLOCKED`；或外审调用失败、截断、交回的内容缺结论或依据，重跑或换另一异种外审方仍不成 | 保持 `review_pending` | 停下交用户；⛔ 不退回同模型审查，⛔ 不当作 Blocker 开修复卡 |
| 材料为空（组内确无代码变更） | 保持 `review_pending`，⛔ 不判通过 | 交用户确认 |
| 用户中断 | 已落定的保持，余下 `review_pending` | 中断位置 |

转 `已完成` **只对本组当前为 `review_pending` 的卡**；成员里 `已完成` / `已取消` 的不动。做了外审的加 `--ext-review-state <值>`（由 L2 yaml 派生）。

### 集中清审

用户经 verify（清审）发起时，跑 `.keel/bin/keel task groups --status review_pending`：`ready=false` 的组不审，报告它列出的未提交卡、等待的修复卡；`ready=true` 的组各按本节做一次。已在本次调用里审过的组不重复审、不重复外审。

### post-commit Blocker 恢复

- 默认 fix-forward：开修复卡追加新提交，不 revert（原子提交已落盘）。
- revert 仅限已落盘代码主动有害且 fix-forward 无法快速处理，须 AskUserQuestion 确认。
- 修复卡审过前，该组卡不转 `已完成`。

## move 档

`move` 档（纯移动、行为不变的拆分搬移）不进组审查，Commit 1 后直接 `已完成`；完成门检查见 [constraints.md § 完成门](../../shared/constraints.md#完成门工具检查)，此处只写判定规则。

- 证据：`keel move-check <范围> [路径]` 打印搬动行数、胶水行数与胶水清单（带行号，逻辑类标注），退出码恒 0——它是证据，不是门禁。
- 判定以 `move-check` 输出为准：胶水清单里有标为逻辑的行 → 不是纯移动，升 `guarded`，进组审查。执行者交卡前先跑一次，不合规自己升 `guarded`；合规的胶水清单随交卡发回，派单方按批过目一次，不逐卡审。
- 派单方事后否决：不回滚已完成的卡，另开修复卡，`derived_from` 指向原卡。
