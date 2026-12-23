---
name: standards
description: 编写或审查代码、测试代码、技术文档时提供规范：代码（MTE、命名、注释、日志）、测试（断言、Mock、覆盖率与变异阈值、分支覆盖）、技术文档（信息组织五条原则）。系统性重构执行用 refactor；设计 keel 用例文档用 verify；仅查 Markdown 排版用 markdown-style。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion
---

# 规范

规范索引：按任务读对应维度的 reference，本文件只放路由与跨维度共用的反馈分级。

接受中英文提问，中文回复。

## 路由

| 任务 | 读 |
|------|----|
| 写或审代码（MTE、阈值、命名、注释、日志、错误处理、安全、设计原则、最小审查清单） | [references/code.md](references/code.md) |
| 写或审测试代码（断言、Mock、覆盖率与变异阈值、分支覆盖分析） | [references/testing.md](references/testing.md) |
| 写或审技术文档（信息放哪里、编号定义、引言、重复结论、上下文） | [references/documentation.md](references/documentation.md) |

**MTE**：代码须可维护（Maintainability）、可测试（Testability）、可扩展（Extensibility），检查点见[代码规范](references/code.md#核心原则mte)。

## Code Review

### 反馈分级

> 全仓反馈分级**元语义**（Blocker/Suggestion/Question/Nice 的含义与处置要求）以本表为权威；各审查场景（verification-flow / ui-quality-checklist / adversarial-review 等）只定义领域特定判定条目，不重定义级别含义。

| 级别 | 标记 | 含义 | 要求 |
|------|------|------|------|
| 阻塞 | `[Blocker]` | 必须修复才能合并 | 安全问题（含安全编码红线）、逻辑错误、命名/注释/日志黑名单、错误吞异常/丢 cause/对外泄露内部、DIP 违反 |
| 建议 | `[Suggestion]` | 建议修改但不阻塞 | 超[核心阈值表](references/code.md#核心阈值表)的建议值或最大值（超最大值须拆分或写明理由）、代码风格、小优化 |
| 疑问 | `[Question]` | 需要作者解释 | 不理解的设计决策 |
| 赞 | `[Nice]` | 写得好的地方 | 鼓励好的实践 |

> verify 与 adversarial-review 的 P1 = `[Blocker]`，P2 / P3 = `[Suggestion]`。

## 参考资料

| 文件 | 内容 |
|------|------|
| [references/code.md](references/code.md) | 代码规范与最小审查清单 |
| [references/testing.md](references/testing.md) | 测试规范、核心阈值表与分类型指南索引 |
| [references/documentation.md](references/documentation.md) | 技术文档信息组织五条原则 |
| [references/mte-examples.md](references/mte-examples.md) | 模块/函数/可测试性/YAGNI 正反例代码 |
| [references/naming-examples.md](references/naming-examples.md) | 命名正反例、大小写惯例、命名空间例外 |
| [references/refactor-signals.md](references/refactor-signals.md) | Code Smells 信号 |
| [references/review-rubric.md](references/review-rubric.md) | Review 详细清单与输出格式 |
