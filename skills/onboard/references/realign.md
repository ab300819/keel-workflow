# onboard Realign 实例化

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 当前 spec_version

**`context.v1`**（MVP 起点）

## Migration Matrix（保留字段）

### v1 → v2（未来启用）

| 分级 | 变更项 | 修复动作 | 判据 |
|---|---|---|---|
| additive | （示例）新增"近期变更"章节 | 追加章节占位，标注更新模式时填充 | §章节缺失 |
| restructuring | （示例）"快速开始"字段结构变更 | AskUserQuestion 呈现 before/after | 字段格式不匹配 |

## Realign 子流程

入口：pipeline 的规范回扫在握手 `task` 中指明「回扫上下文」。

流程：
1. 扫描 `docs/devdocs/00-context.md`
2. 对照 Matrix 定位结构差距
3. additive → Edit 补齐（需扫描项目的章节标记 "待更新模式填充"，不自动执行扫描）
4. restructuring → AskUserQuestion
5. 尾部追加 Realign Log

## 约束

- ❌ 不触发项目扫描（那是更新模式的职责）
- ❌ 不修改已填充的项目信息内容
- ✅ 结构差距补齐后，如用户要新数据 → 提示请 `/onboard` 更新上下文
