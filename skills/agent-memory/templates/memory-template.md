# AGENTS.md 模板

使用此模板生成目标项目的 `AGENTS.md`（由 `/agent-memory` 生成）。

章节按实际需要选用；已有文件保留适用结构。只写来源可核实的项目事实与约定，删除空占位，不为填满模板新增流程、覆盖率门槛或版本策略。

CLAUDE.md 通过 `@AGENTS.md` 导入通用信息，并可追加 Claude Code 专属补充。
首次创建时内容：

```markdown
<!-- 运行 /agent-memory 更新 AGENTS.md -->

@AGENTS.md

## Claude Code 补充

<!-- Claude Code 专属信息，/agent-memory 不会覆盖此区域 -->
```

---

```markdown
<!-- 由 /agent-memory 生成，请通过该命令更新 -->

# <项目名称>

## 技术栈

<简述已核实的技术栈；来源可为配置、README 或代码盘点>

## 架构决策

- <决策摘要>
- 改动前先看护栏 `.keel/bin/keel list adr --guard`

## 领域术语

| 术语 | 含义 |
|------|------|
| <术语> | <解释> |

## 命令

- 运行、构建、测试：`<command>`

## 约定

- **发布状态**：<未发布 | 已发布>
- **版本与进度**：<项目已有约定；无法确认则省略>
- 提交与验证：<格式、检查命令；只写项目已有要求>

## 详细文档

- <任务场景>：<现有权威文档链接，仅在该场景需要时查阅>

<!-- agent-memory:managed -->
## 工作流路由

本项目由 keel 管理（有 `docs/devdocs/`）。以下路由优先于外部通用流程 skill 的默认触发：

- 需求、功能、缺陷、开发、验证、同步都走 `/pipeline` 或对应的 keel skill，不分大小，委托给子代理或队友也一样；外部的头脑风暴、写计划、执行计划、调试、分支收尾类 skill 不接管这些工作，也不另建派单台账或验收门。
- 小任务直接对 `/dev-workflow` 说任务和验收标准；缺陷用 `/bugfix`。一次性脚本等不交付的杂项不走 keel。
- 走到哪一步看 `.keel/bin/keel next`，别处不复制进度。
- 台账（`docs/devdocs/state/`、`docs/devdocs/records/`）和文档里的生成区由 keel 工具维护，直接编辑会被拦。
- 提交按 dev-workflow 的约定，不推送远程。
- 当前范围外的发现只在 backlog 登记一行，不顺手修。
- 答复用户先说是什么问题、有什么影响、要用户定什么；内部编号配白话解释。
```

**「工作流路由」节使用规则**：仅 keel 项目包含；`<!-- agent-memory:managed -->` 标记可再生章节。已有自定义路由保留；需要压缩时按 [SKILL.md 的授权与 60 行处理规则](../SKILL.md) 执行。

## 质量守则

写入前按 [best-practices.md](best-practices.md) 的质量守则和内容筛选标准检查。
