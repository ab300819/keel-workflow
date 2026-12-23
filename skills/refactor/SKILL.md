---
name: refactor
description: 执行现有代码的结构性重构或技术债改造，并验证行为保持一致。一般代码规范审查用 standards。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, TodoWrite
---

# Refactor

系统化重构 skill，确保重构过程安全、可追溯、符合质量标准。

接受中英文提问，中文回复，文档用中文。

## Trigger Conditions

- 用户需要重构现有代码
- 用户要求优化代码质量
- 用户提到技术债、代码改造
- 用户要求审查并改进现有实现

## 核心原则

### 与其他 Skills 的协作

| 场景 | 协作 Skill | 说明 |
|------|------------|------|
| 代码无法测试 | `/retrofit` | 建立基线记录现状与外部约束，再与用户确认目标行为后重写 |
| UI 重构 | [UI 质量检查清单](../dev-workflow/references/ui-quality-checklist.md) | 布局、token、交互状态等判据 |
| 代码质量检查 | `/standards` | 应用 MTE 原则 |
| 需要文档化 | keel 流程 | 生成规范文档 |
| **编写/补充测试** | `/standards` 测试规范 | 测试质量约束（断言、Mock、变异测试） |
| **重构后更新描述** | `/code-self-describe` | 更新模块自描述（握手 task 写「更新」） |

---

## Step 1: 确定重构范围

### 1.1 用户指定范围

如果用户明确指定了重构范围，直接使用。

```
用户指定范围示例：
- "重构 src/services/user.ts"
- "重构用户认证模块"
- "优化 UserService 类"
```

### 1.2 系统审查（未指定范围时）

使用以下检查清单审查代码：

#### Code Smells 检查清单

> 数值参考 [`/standards` 代码核心阈值表](../standards/references/code.md#核心阈值表)。每项的修复优先级（P0 必须修 / P1 应修 / P2 可选）由你按对可维护性和正确性的影响评估，审查报告里逐项写依据；用户在下方选择重构范围时裁定。

| 问题类型 | 信号 |
|----------|------|
| 过长函数 | 超核心阈值表函数长度 |
| 过多参数 | 超核心阈值表参数数量 |
| 过深嵌套 | 超核心阈值表嵌套深度 |
| 重复代码 | 多处相似代码块 |
| 上帝类 | 单文件过大或承担多项职责 |
| 特性依恋 | 频繁访问其他类数据 |
| 数据泥团 | 多参数总是一起出现 |

#### 审查报告模板

见 [report-template.md § 审查报告模板](references/report-template.md#审查报告模板)。

### 1.3 用户确认

使用 AskUserQuestion 让用户确认重构范围：

```
发现以下问题，请选择要重构的范围：

1. **全部重构** - 按优先级依次处理所有问题
2. **仅 P0** - 只处理必须修复的问题
3. **指定范围** - 手动选择要重构的项目
4. **暂不重构** - 仅保存审查报告
```

---

## Step 2: 评估测试状态

### 2.1 测试状态分类

> 本文件的「达标」都指 [`/standards` 测试核心阈值表](../standards/references/testing.md#核心阈值表)的达标值，不在此写数字。

| 状态 | 条件 | 下一步 |
|------|------|--------|
| 充分 | 行覆盖、分支覆盖都达标 | → Step 3 |
| 不足 | 有测试但覆盖未达标 | → Step 3 |
| 无测试 | 目标范围无测试文件 | → Step 3 |
| 不可测试 | 代码结构导致无法编写有效测试 | → Step 4 重写流程 |

### 2.2 可测试性评估

判定参考（不是计数规则）：

```
不可测试的代码特征：
- [ ] 硬编码外部依赖（数据库、API、文件系统）
- [ ] 无法注入依赖（构造函数中 new 具体类）
- [ ] 业务逻辑与 IO 混合，无法分离
- [ ] 全局状态依赖
- [ ] 无法 Mock 的第三方库深度耦合
```

判为"不可测试"按 [`confirm/route-proposal`](../shared/constraints.md) 处理：进入重写流程前向用户说明判定与证据（命中哪些特征、为什么写不出有效测试），由用户确认；无确认点时取保守侧——先补表征测试，不转重写。

---

## Step 3: 补测试并执行重构

每个重构项按[单卡流程](../shared/card-flow.md)做：第 2 步写表征测试（期望取自当前行为，应全绿）；目标范围的行覆盖率和分支覆盖率均达到 Step 2.1 引用的达标值后，才开始改实现；重构后保持全绿。插槽取值：

| 插槽 | 取值 |
|---|---|
| 验收依据 | 重构前行为（表征测试） |
| 提交登记、注错记录 | `05-refactor-report.md` 对应重构项 |
| 冻结检查 | `git diff <Commit T> <Commit 1> -- <测试文件>` 为空 |

#### 普通代码重构

应用 `/standards` MTE 原则：

| 问题 | 重构手法 | 验证 |
|------|----------|------|
| 过长函数 | 提取函数 | 测试通过；仍超阈值处写明理由 |
| 过多参数 | 参数对象 | 同上 |
| 过深嵌套 | 早返回、提取函数 | 同上 |
| 重复代码 | 提取公共函数 | 无重复块 |
| 上帝类 | 拆分职责 | 每类单一职责 |

#### UI 代码重构

UI 重构的布局 / token / 交互状态 / 空状态等审查判据见 [dev-workflow 的 ui-quality-checklist](../dev-workflow/references/ui-quality-checklist.md)；要改视觉设计时用可用的 UI 设计类 skill。

重构特有、上述两处都不覆盖的三条：

- [ ] 动画只使用 `transform` / `opacity`（其余属性触发重排，重构中最易引入性能回归）
- [ ] 遵循 `prefers-reduced-motion`
- [ ] 优先使用组件库已有的可访问原语，不自己实现交互控件

## Step 4: 重写流程

当代码被判定为"不可测试"时，进入重写流程。详见 [references/rewrite-flow.md](references/rewrite-flow.md)。

---

## Step 5: 验证与报告

### 5.1 验证清单

- [ ] 无新增 lint 警告
- [ ] 功能行为不变

### 5.2 重构报告模板

详见 [references/report-template.md](references/report-template.md)

---

## Output

### 输出文件

```
docs/devdocs/
├── 05-refactor-audit.md        # 代码审查报告（Step 1）
├── 05-refactor-plan.md         # 重构计划（Step 1 确认后）
├── 05-refactor-report.md       # 重构报告（Step 5）
└── 05-refactor-rewrite.md      # 重写报告（如适用）
```

### 文件命名规则

- 普通重构：`05-refactor-*.md`
- 针对特定模块时文件名不变，在文档标题和正文里写明模块（布局清单只登记了 `05-refactor-{audit,plan,report,rewrite}.md`，带模块名的文件会被判为待分类路径）

---

## Constraints

- [ ] **重构后覆盖率不得降低**
- [ ] **不得在重构中添加新功能**
- [ ] **必须生成重构报告**，报告包含前后对比
- [ ] 重写时必须生成 keel 文档

---

## Error Handling

详见 [references/error-handling.md](references/error-handling.md)（测试失败、覆盖率不足、代码不可测试）

---

## Integration with keel

详见 [references/devdocs-integration.md](references/devdocs-integration.md)（流程位置图、调用关系图）
