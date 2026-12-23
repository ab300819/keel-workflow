# 沉淀经验

sync 的「沉淀经验」阶段：开发周期结束后，提取本轮的模式、陷阱和关键决策，沉淀为可复用的知识。追溯同步确保「这次做对了」，本阶段确保「下次也能做对」。用户说「沉淀经验」「提取模式」「总结这轮踩过的坑」，或 pipeline close、dev-workflow 批末委托时执行；用户只要预览时不写文件，只要检查时只做[系统学习检查](#系统学习检查)。

## 流程

1. 回顾本轮：读 `verify-report.md`（若存在）、`04-dev-tasks*.md`（状态读生成区或 `.keel/bin/keel task list`）、`git log` 和对话里的关键决策。
2. 提取候选：正面模式、陷阱及修复、关键决策及理由、可复用的代码或架构模式、验证盲区。
3. 去重：扫描 `docs/devdocs/patterns/`，相似的跳过或标记为更新。
4. 展示候选列表，由用户选择写入、跳过或修改；⛔ 未经确认不写入。
5. 写入 `docs/devdocs/patterns/<kebab-case-name>.md`（结构按 [pattern 模板](../templates/pattern.md)），已有模式就地更新。
6. 模式有项目级影响时，建议用户用 agent-memory 更新 AGENTS.md，本阶段不直接改它。
7. 做系统学习检查。

## 什么值得提取

| 类型 | 信号 | 示例 |
|------|------|------|
| 正面模式 | 解决了反复出现的问题 | 「用 Strategy 模式解耦支付渠道」 |
| 陷阱 | 踩坑后修复，且可能再次遇到 | 「SQLite 并发写入需要 WAL 模式」 |
| 决策 | 有明确取舍，且理由不显而易见 | 「选 SSR 而非 SPA，因为 SEO 需求」 |
| 工作流 | 发现了更高效的开发流程 | 「先写集成测试再拆单元测试」 |
| 验证盲区 | verify 未检出、后来暴露的缺陷 | 「运行与验收没发现跨模块副作用」 |

不提取：项目特有且不可复用的细节、显而易见的做法、临时 workaround（除非标为临时）、AGENTS.md 或 SKILL.md 已覆盖的规则。

模式必须写明问题背景、解决方式、适用条件和禁忌条件，并且具体到换个项目照着做能落地；写不到这一步的是总结，不是模式。

## 验证盲区

发现 verify 未检出的问题时，追加到 `docs/devdocs/patterns/verify-blindspots.md`。verify 启动时会读这个文件，把其中的检查项加进本轮检查：

```markdown
## [日期] 盲区描述

- **维度**: 运行与验收 / 文档对齐 / 开发就绪 / 对抗式验证
- **遗漏内容**: verify 没检出的问题
- **根因**: 当前检查规则为什么检不出
- **建议检查项**: verify 应新增的检查
- **来源**: 怎么发现的（Bug 报告 / 上线反馈 / code review）
```

盲区信号：运行与验收通过但后来发现 Bug；文档对齐通过但实现走了别的路；对抗式验证没检出的质量问题；开发就绪通过但开发中发现任务定义不足。

## 系统学习检查

每次都做：回顾本轮问题与解法，判断哪些值得沉淀为规则、模板或自动检查，值得的写明目标位置；结论输出到对话，不单独生成文件。

## 边界

只新建或更新 `docs/devdocs/patterns/`，不改代码，也不改其他 keel 文档。

## 摘要字段

在 sync 的 `summary.details` 里加 `compound`：`patterns_extracted`、`patterns_updated`、`patterns_skipped`，以及 `system_learning`（`rules_gap`、`template_gap`、`checker_gap`、`verify_blindspots`）。`output_files` 列出写入的 `patterns/*.md`；下一步通常是 agent-memory 更新记忆文件。
