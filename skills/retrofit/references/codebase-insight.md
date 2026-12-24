# 只读盘点代码

retrofit 的「只读盘点代码」阶段：只读分析现有代码库，输出结构化的系统现状盘点，写 `docs/codebase-insight.md`。不做需求推导、不做设计判断、不分配编号。用户说「盘点一下代码库」「分析系统边界和模块」，或 retrofit 建基线、system-design 需要清单时执行。写盘点报告是本阶段自身的产物，不算修改被分析的代码（[`readonly/codebase-insight`](../../shared/constraints.md#6-只读--dry-run-规则)）。

## 与其他 skill 的边界

| skill / 阶段 | 职责 | 本阶段不做的 |
|-------|------|------------------------|
| retrofit 建基线 | 建立项目基线（`00-baseline.md`：目的边界 / 外部硬约束 / 护栏 / 已知未知） | 问人、判断意图、给不确定性定安全默认动作 |
| code-self-describe | 模块级 CLAUDE.md | 文件级描述、依赖图生成 |
| `health-lint --report drift` | 扫描 keel 产物的 `spec_version` | 本文件用自己的 `schema_version` + `commit_hash`，drift 报告只单列、不计入，失效就重扫 |

## 运行方式

默认先查缓存，命中则跳过；用户要求「强制重扫」或缓存失效时全量扫描。

## 缓存机制

下面任一条成立就全量重扫，否则缓存命中（`status: success, cache_hit: true`）：

- 用户要求强制重扫，或 `docs/codebase-insight.md` 不存在；
- frontmatter 的 `schema_version` 与本文不一致；
- 自 `commit_hash` 以来，扫描范围内的代码有变更。

未提交的变更不算，需要时强制重扫。

「有变更」的判法是 `git diff --quiet <commit_hash> HEAD -- <scan_scope>`（排除文档目录），⛔ 不是直接比较 `commit_hash` 与 HEAD：那样提交本报告或任何纯文档改动都会让缓存失效，等于永不命中。多代码根时 `commit_hash` 逐根记录（`<label>@<sha>`），逐根比较，任一有变更即重扫。

## 扫描

看清五件事：项目结构与入口、对外接口（方法、路径、处理函数）、数据对象（字段与关联）、技术栈、配置和环境带来的约束。按下面的结构写出，更新 frontmatter。只写代码里看得到的，拿不准的进「未确定项」。

## 输出规范

文件路径：`docs/codebase-insight.md`

### frontmatter（必须字段）

```yaml
---
generated_at: 2026-03-26T10:00:00+08:00
commit_hash: "a1b2c3d"
scan_scope: "src/"                 # 扫描根目录
tech_stack: "Node.js + Express + PostgreSQL"
schema_version: "1.0"
---
```

### 章节结构（标题和顺序固定，消费方按标题定位解析）

```markdown
# 代码盘点

## 系统边界
- 入口点：...
- 外部依赖/集成：...

## 核心模块
| 模块 | 路径 | 职责摘要 |
|------|------|---------|

## 公开接口
| 方法 | 路径/签名 | 所属模块 |
|------|----------|---------|

## 关键数据对象
| 对象 | 关键字段 | 关联 |
|------|---------|------|

## 技术栈与约束
- 语言/框架：...
- 数据库：...
- 已知约束/限制：...

## 未确定项
- [ ] 项目描述（每项为 checkbox 格式）
```

### schema 约束

- 章节标题和顺序固定，不可增删或重排（唯一例外：多代码根时在末尾追加「仓间关系」小节，见下）
- frontmatter 必须包含 `generated_at`、`commit_hash`、`scan_scope`、`schema_version`
- 未确定项使用 `- [ ]` checkbox 格式
- 表格列数固定，可为空但不可省略列

### 多代码根

盘点范围是 `workspace_context.code_roots` 各路径（`inline` 时为单项，`path` = 仓库根绝对路径，**本阶段不按拓扑分支**）。代码根取自 握手 `workspace_context`（[shared/constraints.md](../../shared/constraints.md) §3 `task/workspace-context`；未传入时按 `inline` 缺省）。**代码根多于一项时**：

- **逐个代码根盘点**，产出的模块 / 接口 / 数据对象一律带 `<label>/` 前缀限定，避免跨仓重名混淆
- **必须额外产出「仓间关系」小节**：依赖方向（谁调谁）、接口契约面（跨仓的 API / 消息 / 共享数据结构）、版本耦合点（改一边必须同改另一边的地方）。多代码根场景的价值主要在此——单仓时这节不存在
- 产物恒写 `<workspace_context.docs_dir>/codebase-insight.md`，**不往任何代码根写文件**（判据见 `capabilities.code_dir_write_policy`）

## 摘要字段

单独受托做盘点时按 [yaml-summary-v1](../../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回，`skill: retrofit`。`output_files` 为 `docs/codebase-insight.md`；缓存命中时为空，details 只含 `cache_hit`、`prev_commit`、`curr_commit`、`schema_version`。下一步由调用方决定。`summary.details` 私有字段：

```yaml
cache_hit: true | false
prev_commit: "a1b2c3d"
curr_commit: "e4f5g6h"
schema_version: "1.0"
module_count: 5
interface_count: 23
data_object_count: 8
tech_stack: "Node.js + Express + PostgreSQL"
```
