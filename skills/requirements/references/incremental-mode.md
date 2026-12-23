# 增量模式详解

## 编号扫描

F、REQ、AC 分别取所有 01 资源中的最大号加一，无号从 001 起。按下列命令直接扫描主文件（含 inline）、新旧分册、`requirements/` 和需求归档，不读快照（`-w` 整词匹配 + `-n` 数值序，理由见 [shared/constraints.md](../../shared/constraints.md)）：

```sh
# F / REQ / AC（存量文档可按需加 US / CON）—— 包括分册和已归档编号
for k in F REQ AC; do
  printf '%s: ' "$k"
  find docs/devdocs -type f \( -path 'docs/devdocs/01-requirements.md' \
    -o -path 'docs/devdocs/01-requirements-*.md' -o -path 'docs/devdocs/requirements/*.md' \
    -o -path 'docs/devdocs/archive/01-requirements-archive.md' \) -exec grep -owhE "$k-[0-9]+" {} + \
    | sed "s/$k-//" | sort -n | tail -1
done
```

⛔ **不得用裸 `grep -o` + 字典序 `sort`**：`UT-001` 里含 `T-001`（会产出幻影 `T` 编号）；字典序会把 `T-9` 判得比 `T-106` 大。

```markdown
## 当前状态

| 类型 | 当前最大编号 | 下一编号 |
|------|-------------|----------|
| 目标 (F) | F-003 | F-004 |
| 需求条目 (REQ) | REQ-008 | REQ-009 |
| 验收标准 (AC) | AC-015 | AC-016 |
```

## 追加格式

```markdown
---

## 功能迭代 v2: <功能名称> (2024-01-15)

> 本次新增 F-004，包含 2 条需求条目、5 个验收标准。

### F-004: <功能名称>

**描述**：<为什么做、谁受益>

**需求条目**：

| 编号 | 类型 | 所属 F | 需求 | 非目标 |
|------|------|--------|------|--------|
| REQ-009 | 功能 | F-004 | <一句话> | — |

**验收标准**：

| 编号 | 标准 | 验证方式 | 档 |
|------|------|----------|----|
| AC-016 | <标准1> | <如何验证> | |
| AC-017 | <标准2> | <如何验证> | |
```

## 修订既有条目

修改已有 01 条目按来源分列，各自沿用原规则，不互相套用（board、feature 与本 skill 都链接本节）。

**评审回写**：存量 US / CON 只读，修改意见转为新增需求建议；修改既有条目直接修订正文，编号不变，REQ/AC 表结构零改动，在所属 F 行「变更历史」列记 `评审修订(<条目号>) <日期>`，修订后校验 F→REQ→AC 无断链并同步追溯矩阵；无所属 F 的章节级修订，能关联受影响 F 就登记该 F 行，否则在被修订章节末尾追加 `> 评审修订 <日期>:<变更摘要>`；删除条目标废弃不物理删（状态列或前缀标注），保留编号占位，物理清理属 sync 归档。

**需求变更**：在原 F-XXX 下标注变更，更新 REQ/AC/测试，记录原因。

## inline 条目

dev-workflow 轻量入口建 stub 和回填时按本节写 01。

- stub：文件不存在时按下方模板建最小骨架；已存在时在 `## 4. 验收标准` 下创建或复用 `### Inline stubs(待回填)` 小节追加，不动其他章节。

```markdown
---
generated_by: dev-workflow(inline-entry)
spec_version: <requirements 当前 spec_version>
generated_at: <日期>
---
# 需求文档(inline 最小骨架)

> 本文件由 inline 入口创建,仅含内联 AC;F/REQ 与完整章节待回填(/dev-workflow)。

## 4. 验收标准

### Inline stubs(待回填)

#### AC-XX: <内联验收标准原文>
- 所属: —(inline)
- 来源: inline(<日期>)
```

- 回填（仅手动，用户发起，由 dev-workflow 执行）：

1. **预检(全部通过才开始写入)**:
   - 确定所属 F、REQ(选定或新建,编号续编);
   - 确认目标端无同 ID AC 定义,有则 ⛔ 禁止继续
     恢复方式:人工裁定重复 ID 归属(保留一处定义),再重跑预检;
   - 记录将修改文件的原始片段(用于失败恢复)。
2. **写入**:
   - 将 inline AC 从 `### Inline stubs(待回填)` 区**移动**(非复制)到对应 REQ 下,编号不变;
   - 补 `01` 追溯矩阵行;如已有 `03-test-cases.md`,补对应矩阵行(无 03 则跳过并提示);
   - `04` 任务条目 `—(inline)` 改为真实 F/REQ 引用,`来源` 改为 `inline(已回填 <日期>)`;台账同步 `.keel/bin/keel task set <id> --batch F-xxx`,未审完的卡随之归入该 F 的审查组。
3. **失败恢复**:任一写入失败,按记录的原始片段恢复已写文件,并报告恢复结果。
4. **收尾校验**:联合扫描确认该 AC 在 `docs/devdocs/` 恰有一处定义。

## 返回值

增量模式完成后，返回新增编号列表供调用方使用：

```text
新增编号：
- F-004
- REQ-009, REQ-010
- AC-016 ~ AC-020
```
