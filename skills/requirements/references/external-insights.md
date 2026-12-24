# 吸收外部资料（外部建议）

requirements 的「吸收外部资料」阶段：把 UI/UX 审查、文档调研、外部参考（竞品、最佳实践、开源项目）和内部反馈里的改进建议逐条整理，经用户确认后按去向记录。用户可以直接描述，也可以给 URL（用 WebFetch 提取摘要）或审查报告文件。各来源的输入方式、关注点和示例见 [source-types.md](insights/source-types.md)，完整对话示例见 [examples.md](insights/examples.md)。

## 流程

1. 识别来源，逐条整理建议：来源（外部参考附链接）、现状、建议、影响范围、优先级。用 `.keel/bin/keel backlog list --fields id,status,note,origin,reason` 查有没有提过（没初始化的项目跳过）：拒绝过的附上当时的原因；还在暂缓的，沿用它的编号，不再登记一条。
2. 用 AskUserQuestion 确认。批量确认前展示完整列表，编号只用于这次对话；每条给出建议去向和一句理由，由用户确认或改判。⛔ 未经确认不写入任何去处。
3. 按[记录顺序](#记录顺序)写到各自的[去向](#去向)。
4. 现在就做的需求接[下一步](#下一步)。

## 去向

| 用户的决定 | 记到哪 | 怎么做 |
|---|---|---|
| **需求**，现在就做 | 目标、需求条目、验收标准 | 本阶段按[写成需求](#写成需求)写 |
| **决策**（为什么这么定、权衡了什么） | 架构决策（ADR） | 交 system-design（设计），握手 `task` 写「登记决策」、决策内容和出处，写法见[登记](../../system-design/references/adr.md#登记)，出处写进 `why` |
| **经验**（下次遇到同类问题怎么办） | `docs/devdocs/patterns/` | 交 sync，写法见[沉淀经验](../../sync/references/compound.md)，出处一并交给它 |
| **缺陷** | 缺陷记录（BUG） | 交 bugfix，握手 `task` 写「只登记」，写法见[缺陷记录](../../bugfix/SKILL.md#缺陷记录)，出处简写在 `title` 末尾，`found_by` 取最接近的值。要马上修的见[记录顺序](#记录顺序) |
| **丢弃**（这次特有、不会再遇到） | 不记 | — |
| 确认要做，但**暂缓** | 暂缓项（BL） | 按 [backlog 命令](../../backlog/SKILL.md#cli-入口)入池：`--by requirements`，`--origin` 写出处。本来就在暂缓的保持原样 |
| **拒绝**，但原因值得留下 | 已关闭的 BL | 同上入池，随即 `backlog close <编号> --reason "<拒绝的原因>"`，免得下次又被提一遍。本来就在暂缓的直接关旧的那条，不重新入池 |

## 记录顺序

1. 全部丢弃就到此结束。有要记的，而项目还没有 `docs/devdocs/records/meta.json`，先做 pipeline [开始需求](../../pipeline/SKILL.md#开始需求)的第 1 步。
2. 在当前分支登记决策、经验、缺陷、暂缓项和拒绝的；决策、经验、缺陷从旧暂缓项来的，按[消费侧转化路径](../../backlog/SKILL.md#消费侧转化路径)重新激活旧的那条。然后提交，再往下走：先开分支再提交，后面的 `req start` 会拒绝；一直不提交，这些记录会混进需求分支，主分支上看不到。例外：当前在需求分支上，要马上修的缺陷又不属于这个需求，这条不在当前分支登记，直接走 bugfix 场景，由它在修复分支开始需求后登记；从旧暂缓项来的，旧的那条在它所在的分支直接 `backlog close`，原因写转到哪条分支修，不走重新激活。
3. 要马上修的缺陷按[在哪个分支修](../../bugfix/SKILL.md#在哪个分支修)处理，不必等它修完再往下走。
4. 现在就做的需求：没有进行中的需求就按[需求随分支走](../../shared/constraints.md#需求随分支走)开始一个，再写成需求；从旧暂缓项来的，写好后重新激活旧的那条，一起提交。

直接调用时全部由本会话做，交给别的 skill 的几条也按链接的写法接着做。受托时只做第 4 步的写入，并且要已有进行中的需求；其余连同还不能写的需求都放进[摘要](#摘要字段)，由派你的会话按这个顺序收口（写权见 [ledger/state-writers](../../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)）。

## 写成需求

先按 requirements [步骤](../SKILL.md#步骤)的「建 01」做，再照[成组写入](../SKILL.md#成组写入)，目标的 `origin` 写出处（来源和链接）；已有目标能容纳的，只在它下面加需求条目和验收标准，出处补进它的 `origin`。从旧暂缓项来的，`origin` 里还要写它的 BL 编号。

## 下一步

没有现在就做的需求时到此结束。有的话，写好后把新增编号交 pipeline 的[功能流程](../../pipeline/references/feature-flow.md)，由它判档位并往下走；条目已经写好，它写需求的那一步只核对，不重写。

## 摘要字段

`summary.details` 在 requirements 私有字段之外加：

| 字段 | 内容 |
|---|---|
| `source_type` | ui_review / doc_research / external_ref / internal_feedback |
| `insights_collected` / `insights_confirmed` / `insights_rejected` | 收集、确认、拒绝的条数 |
| `handoffs` | 要交给别的 skill 的决策、经验、缺陷，每条写目标 skill、内容、出处；缺陷写明要不要马上修，从旧暂缓项来的写 BL 编号 |
| `backlog_pending` | 受托时待落账的暂缓项。待登记：短名、一句话、出处，拒绝的另写原因；待重新激活：BL 编号、`target_flow`、`target_id`；待关闭：旧 BL 编号、原因 |
| `requirements_pending` | 受托时已确认、因为没有进行中的需求而没写的需求，每条写内容、出处和 BL 编号（有的话）。`status` 仍为 `success` |

自己登记了暂缓项时，`new_ids.backlog_entries` 填编号。
