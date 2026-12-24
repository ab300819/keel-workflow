# UI 质量自查清单

> 适用于 🟢 UI 卡：做卡时生成 UI 验收清单并按清单取证；组审查时 verify 按本清单核对（无设计稿时代替 UI 对齐）。
> 分级使用 Blocker/Suggestion，级别元语义以 [`/standards` 反馈分级表](../../standards/SKILL.md#反馈分级) 为权威。

## 与 verify UI 对齐的边界

检查维度可重叠（均关注布局/色值/交互等），区分点在于证据来源、时机和门禁强度：

| 区分点 | 本清单（静态） | verify UI 对齐 |
|--------|---------------------------|----------------|
| 时机 | 做卡取证、组审查核对 | 组审查（有设计稿时） |
| 证据来源 | 纯代码审查（静态） | 截图对比 + 工具辅助（运行态） |
| 门禁强度 | 轻量门禁（Blocker/Suggestion） | 完整分级报告（P1-P3） |
| 设计稿 | 不要求 | 必须提供 |
| 感知类判断 | 不做（改用静态代理指标） | 做（视觉对比） |

## 设计稿读取协议

🟢 UI 卡在读卡时，若 `01-requirements.md` 存在 `## 设计资产`（design_context）：

1. 读取 design_context，确认 `design_files.available` 和 `component_library.available`
2. 根据 access_method 选择获取方式：
   - `structured_dsl` → 调用 MasterGo `getDsl` MCP 获取设计 DSL
   - `node_tree` → 调用 Pencil `batch_get` MCP 获取设计节点
   - `vision` → 读取截图/图片文件，AI 视觉分析
   - `manual` → 要求用户描述设计规格
3. 提取的设计信息作为 UI 验收清单与测试的输入
4. 写实现时从 `component_library.location` 读取组件源码/类型定义，优先复用已有组件

> design_context schema 定义见 [requirements/references/design-context.md](../../requirements/references/design-context.md)

## UI 验收清单生成规则

清单在写测试时产出，随 Commit T 落在测试旁或 `audit/<id>/`；能代码化的项写成断言。

生成优先级链：
1. **AC 显式描述** → 直接提取（如"按钮禁用态显示灰色"）
2. **设计 token / 设计系统** → 引用项目已有规范
3. **均无** → 色值/字体/资源项标记 N/A，仅保留交互状态和结构类检查

## 审查维度

所有检查项为**静态可判定的代理指标**。

> **适用范围限定**：仅审查 UI 验收清单中列出的项。清单中标记 N/A 或未列出的项自动跳过，不产生 Blocker。
> 例如：纯展示组件无交互状态时，2-UI.2 交互完整性的检查项全部跳过。

### 2-UI.1 设计还原度（代码视角）

- [ ] 布局结构是否与 AC 描述一致 → Blocker
- [ ] 间距/尺寸是否使用设计 token 或一致的值 → Suggestion
- [ ] 色值是否引用变量/token 而非硬编码 → Suggestion
- [ ] 图标/图片资源路径是否正确且存在 → Blocker

### 2-UI.2 交互完整性

- [ ] AC 或设计稿要求的交互状态（hover/active/disabled/error/loading）是否有对应代码分支 → Blocker；未被要求的状态缺分支 → Suggestion，写明理由
- [ ] 动画是否定义了时长和缓动参数（非无限循环或缺省值）→ Suggestion
- [ ] 表单验证是否有即时反馈逻辑（onChange/onBlur 绑定）→ Blocker
- [ ] 空状态/边界状态是否有条件渲染处理 → Blocker

### 2-UI.3 基础质量

- [ ] 语义化 HTML / 正确的组件层级 → Suggestion
- [ ] 焦点管理：键盘可达、Tab 顺序合理 → Suggestion
- [ ] 触摸目标尺寸 ≥ 44pt（移动端适用时）→ Suggestion
- [ ] 可变长度文本是否应用溢出处理样式（truncate/wrap/ellipsis）→ Suggestion
- [ ] 是否使用响应式布局约束（flex/grid/constraints）→ Suggestion
- [ ] 只有图标的按钮是否有可读名称（Web 用 `aria-label`）→ Suggestion
- [ ] 是否优先用组件库已有的可访问原语，不自己实现交互控件 → Suggestion
- [ ] 动画是否只用 `transform` / `opacity`（其余属性触发重排），并遵循 `prefers-reduced-motion` → Suggestion
- [ ] Web 全屏高度是否用 `100dvh` 而非 `100vh`（移动端地址栏会遮挡）→ Suggestion

> 运行态/感知类判断（"动画是否流畅""实际截图是否匹配设计稿"）统一由 verify（运行与验收）的 UI 对齐或交互实测负责。
> 平台专属检查（SwiftUI 安全区、Android Material 规范等）由对应外部 skill 覆盖，此清单仅含跨平台通用项。

## Blocker 项证据要求

取证（做一张卡第 6 步）必须为**每个清单 Blocker 项**登记至少一类有效证据，Suggestion 项不做硬性要求。

| 证据类型 | 适用场景 | 登记形式 |
|---------|---------|----------|
| 可执行断言（UT / IT / E2E） | 状态切换、条件渲染、表单反馈等可代码化的行为 | 测试文件路径 + `it(...)` / `test(...)` 描述 |
| verify 交互实测证据 | 视觉状态（hover/disabled/色值/间距）、动画呈现 | 截图/trace artifact 路径 + 交互实测报告引用 |
| 手动截图 + 显式豁免 | 自动化成本过高的感知类视觉项 | artifact 路径 + 任务文档登记的豁免原因 |

**门禁规则**：

- ⛔ 清单 Blocker 项**无任何上述证据** → 不做 Commit 1；补断言（新增测试须另做 Commit T）、补 verify 交互实测证据，或在任务文档登记豁免。
- ⚠️ 手动截图 + 豁免路径仅允许用于"自动化成本过高"的感知类项，**不得**用于交互 Blocker（hover/disabled/error/loading/空状态）；交互 Blocker 必须走断言或 verify 交互实测。
- ℹ️ 清单项标记 N/A 或未列出的 Blocker 自动跳过。
