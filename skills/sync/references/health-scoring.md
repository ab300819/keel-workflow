# 追溯健康度评分规则（Health Scoring）

## 偏差检测规则

| 偏差类型 | 检测方式 | 严重程度 |
|----------|---------|----------|
| AC 无测试覆盖 | 追溯矩阵中行为型 AC 行无关联测试（按 [义务按档计算](../../shared/constraints.md#义务按档计算)） | 高 |
| F 无任务闭环 | 目标无关联开发任务 | 高 |
| 孤立编号 | 有定义但没挂到任何 AC / F 的测试或任务（定义见 [audit-mode.md](audit-mode.md)）；「被引用但无定义」是死链，归 health-lint 的 `health/dead-link` | 中 |
| 变更来源失效 | 追溯矩阵的 `<repository>@<sha>` 在对应代码根解析不到 | 中 |
| 状态落后 | 任务已完成但文档状态未更新 | 低 |
| INS 未转化 | 已确认洞察未生成对应需求 | 低 |
| Schema drift | 产物 frontmatter.spec_version 落后 skill 常量（`/verify`（schema 漂移）触发，sync 仅合并其结果） | 信息性（权重 0.05，不阻断 audit） |

## 健康度计算

健康度 = 已覆盖项 / 总检查项 × 100%

检查项包括：
- AC → 测试映射完整性（权重 0.30）
- F → 任务闭环完整性（权重 0.30）
- 编号一致性（无孤立编号）（权重 0.20）
- 状态同步度（权重 0.15）
- Schema drift（权重 0.05，仅合并了 verify 的 schema 漂移结果时计入；关闭时该项权重按前 4 项原比例缩放，最终总分保留 **两位小数**呈现，避免展示抖动）

**Schema drift 计入方式**：
- 扫描结果由 `/verify`（schema 漂移）提供（sync 不自行扫描，只消费结果）
- 计分：`drift_score = (current_count) / (current_count + drift_count + legacy_count)`；无产物时返回 1.0
- 不阻断 audit，只影响总分呈现

修复路由见 [SKILL.md § 偏差修复路由](../SKILL.md#偏差修复路由调度器功能)。

## 引用方

- `sync`：audit 阶段健康度评分
- `verify`（schema 漂移）：提供 schema drift 扫描结果，供本评分的 drift 权重项使用
