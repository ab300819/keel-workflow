# 设计上下文契约（跨 Skill 共享）

> 本文件定义 design_context 的 schema、探测协议和迟到协议。
> 虽放在 requirements/references/ 下，但作为跨 skill 共享定义，被 requirements、system-design、dev-workflow、verify 共同消费。

## Schema

```yaml
design_context:
  design_files:
    available: true | false
    source_type: mastergo | figma | pencil | screenshots | none
    references:
      - name: 登录注册稿           # 设计稿名字，本文档内唯一，别处用它引用
        type: mastergo | figma | pencil | screenshot
        location: "<链接/路径>"    # MasterGo 短链接、Figma URL、.pen 文件路径、截图路径
        pages: ["登录", "注册"]    # 该设计稿覆盖的页面/功能
        access_method: structured_dsl | node_tree | vision | manual
  component_library:
    available: true | false
    name: "<包名或路径>"           # 如 @company/ui-kit 或 src/components
    location: "<node_modules/xxx | src/components/>"
    docs_url: "<可选 Storybook/文档站 URL>"
    access_method: read_source | read_types | docs
```

## access_method 语义与工具映射

| access_method | 语义 | MCP 工具 | 适用来源 |
|--------------|------|---------|---------|
| `structured_dsl` | 结构化 DSL 提取（组件层级、属性、样式） | `mastergo-magic-mcp → getDsl / getComponentLink` | MasterGo |
| `node_tree` | 节点树读取（设计节点结构） | `pencil → batch_get` | Pencil .pen |
| `vision` | AI 视觉分析 | `Read` 工具读取图片 | Figma 截图、标注图 |
| `manual` | 人工输入（无法自动提取） | AskUserQuestion | 无工具支持时的兜底 |
| `read_source` | 读取组件源码和类型定义 | `Read` / `Grep` | 代码包（本地） |
| `read_types` | 仅读取 .d.ts 类型定义 | `Read` / `Grep` | 代码包（node_modules） |
| `docs` | 读取在线文档 | `WebFetch` / `context7` | Storybook / 文档站 |

## 探测协议

requirements 准备输入时调用此协议，通过 AskUserQuestion 收集设计资产信息。

### 询问脚本

**问题 1：设计稿**
> 是否有 UI/UX 设计稿？
> - MasterGo（提供短链接或文件 ID）
> - Figma（提供链接或截图）
> - Pencil .pen 文件（提供文件路径）
> - 截图/标注图（提供图片路径）
> - 暂无

**问题 2：UI 组件库**
> 是否有 UI 组件库？
> - 代码包（提供包名和项目内路径，如 node_modules/@company/ui-kit）
> - 本地组件目录（提供路径，如 src/components/ui/）
> - 有在线文档/Storybook（提供 URL）
> - 暂无

### 探测结果处理

- 有设计稿 → 构造 design_context YAML，写入 01 的「设计资产」章节（被删掉时连同标记 `<!-- keel:section 设计资产 optional -->` 与标题 `## 0.5 设计资产` 补回）
- 无设计稿 → 标记 `design_files.available: false`，写入文档，后续 skill 自动跳过
- 有组件库 → 填充 component_library 字段
- 无组件库 → 标记 `component_library.available: false`

## 迟到协议（被动检测）

设计稿可在任意阶段到达。各 skill 在入口自动检测 design_context 是否存在并消费——这是**被动检测**机制。用户主动声明"设计稿到了"时，由 pipeline 的 design 场景处理（见下方 § 主动推送协议）。两者互补：主动推送将 design_context 写入文档，被动检测在后续 skill 入口自然消费。

按"到达时已完成到哪个阶段"，由对应 skill 负责补写：

| 设计稿到达时 | 要做的事 | 负责 skill |
|-------------|---------|------------|
| requirements 之前 | 写入 01「设计资产」 | requirements（准备输入时询问） |
| requirements 完成后、system-design 之前 | 写入 01「设计资产」；检查 UI 相关 AC 是否需要补充交互状态 | system-design（设计阶段）询问偏好时顺带确认设计稿 |
| 设计完成后、拆任务之前 | 01 设计资产更新走下表 `post-design` 路由（由 requirements 写）；已完成的 API 设计可能需要局部调整 | system-design（拆任务阶段）启动时评估 API 设计影响 |
| 已拆任务后 | 写入 01「设计资产」；给已有的 UI 卡[补设计稿引用](../../system-design/references/task-breakdown.md#补设计稿引用) | requirements 写 01，system-design（拆任务阶段）补 design_ref（同下方 post-tasks） |
| 开发进行中 | 写入 01「设计资产」；生成差异报告（设计稿 vs 已有实现） | 显式请 verify（运行与验收阶段）做 UI 对齐 |

### 设计稿更新

已有 design_context 但设计稿内容变更时：由用户主动声明，不做自动检测。声明后按当前所处阶段对应的动作执行。

## 主动推送协议

用户主动声明"设计稿已到达/已更新"时的处理流程。入口为 pipeline 的 design 场景。

### 阶段检测与路由

Pipeline 扫描 docs/devdocs/ 判断当前阶段，委托对应原子 skill 执行写入：

按表格顺序自上而下，**首个命中即路由**（与 pipeline 现有阶段扫描优先级一致）：

| 阶段 | 检测条件 | 委托 skill | 握手 task 与后续动作 |
|------|---------|-----------|---------|
| pre-requirements | 无 01，也无卡 | — | 仅收集 design_context，接着走新增需求时放进 `inputs` 交给 requirements |
| post-requirements | 有 01，无 02，无卡 | requirements | 设计资产更新 |
| post-design | 有 01 和 02，无卡 | requirements | 设计资产更新 |
| in-dev | 有卡，且有代码提交或任务进行中 | requirements | 设计资产更新，写入后提示请 verify（运行与验收阶段）做 UI 对齐 |
| post-tasks | 有卡，无代码提交且无任务进行中 | requirements → system-design（拆任务阶段） | 先设计资产更新，再补设计稿引用 |

### 收集模式

Pipeline 在委托前通过 AskUserQuestion 收集设计稿信息（复用探测协议询问脚本），然后将结果传递给委托 skill。

| 情形 | 行为 |
|------|------|
| 01 还没有 design_context | initial 模式：完整探测协议询问 |
| 已有 design_context | update 模式：展示已有 design_context，询问变更类型 |

### update 模式合并规则

| 变更类型 | 合并语义 |
|---------|---------|
| 新增设计稿 | `references[]` append，起一个没用过的 `name` |
| 替换设计稿 | 用户指定哪一份，更新该条目的 location/pages，保留 `name` |
| 组件库变更 | `component_library` 局部字段更新，缺省字段保留原值 |

**去重规则**：
- `references[]` 按 `name` 去重，同名视为替换
- `available` 标记仅在用户显式声明"暂无/移除"时变更为 false
- `access_method` 随 source_type 联动更新

### 委托边界

- **Pipeline 职责**：阶段检测 + 收集 design_context + 委托路由
- **requirements 职责**：写入 design_context 到目标文档
- **system-design（拆任务阶段）职责**：post-tasks 阶段给 UI 卡补设计稿引用
- 有卡而没有 01（轻量模式）的按 in-dev 或 post-tasks 处理，01 由 requirements 建
- Pipeline 不直接写入任何文档

## 设计源能力矩阵

各设计源能自动提供的信息级别：

| 需要的信息 | MasterGo | Pencil .pen | Figma | 截图 |
|-----------|----------|-------------|-------|------|
| 页面/组件结构（布局、层级） | ✅ getDsl | ✅ batch_get | ⚠️ 手动 | ⚠️ AI 视觉 |
| 交互状态清单 | ✅ getDsl | ✅ batch_get | ⚠️ 手动 | ⚠️ AI 视觉 |
| 组件映射（设计→代码） | ✅ getComponentLink | ⚠️ 手动 | ⚠️ 手动 | ❌ |
| 样式 token（颜色、字号、间距） | ✅ getDsl | ✅ batch_get | ⚠️ 手动 | ❌ |
| 设计转代码 | ✅ getD2c | ❌ | ❌ | ❌ |
