---
spec_version: verify-report.v1
requirement: {requirement}
generated_at: {date}
verified_commit: <被验代码的完整提交号，代码在别的仓时逐个写 仓名@提交号，文档仓也写>
---
# 验证报告

<!-- keel:generated begin metrics -->
（由工具生成）
<!-- keel:generated end metrics -->

<!-- keel:section 摘要 required -->
## 摘要
<验证范围与 `coverage_scope`；各维度结论与 P1、P2、P3 数量，跳过的写原因；总体结论>

<!-- keel:section 要你知道的 optional -->
## 要你知道的
<有 P1、P2 才写，否则删掉本节。给人看的，不带编号，一条一行：问题是什么、会导致什么；不如退回重做时写明依据>

<!-- keel:section 文档对齐 optional -->
## A. 文档对齐

### A1. 原始需求 → 需求
<回查结论摘要：遗漏、偏移、多出来的各几条；明细链接到 readiness-report.md 的「回查」；没做的写原因>

### A2. 需求 → 设计
<每条行为型 AC 的落点；设计孤立项；设计内部不一致>

### A3. 需求 → 用例
<每条行为型 AC 的正常与异常路径；跨需求流程是否走得通>

<!-- keel:section 实现正确性 optional -->
## B. 实现正确性

### B1. AC 满足度
<每条 AC：实现位置、独立证据、满足、部分满足或未满足>

### B2. 设计符合度
<每处偏离：设计怎么写、实现是什么、严重程度；没有写「无」>

### B3. 追溯完整性
<缺独立行为证据的 AC：现有证据、缺什么；没有写「无」>

### B4. IT 断言完备性
<量化了期望才写：用例、期望几类、实际几类、判定；否则删掉这一小节>

<!-- keel:section 界面对齐 optional -->
## C. 界面对齐
<设计稿来源与版本；与 AC 的对照；设计稿与实现截图的对照；布局、间距、颜色、字体、交互状态、响应式各自的差异与严重程度>

<!-- keel:section 问题汇总 required -->
## 问题汇总
<每条：严重程度、维度、位置、问题、修复建议；没有写「无」>

<!-- keel:section 修复路由 required -->
## 修复路由
<每类问题交给哪个 skill；没有写「无」>
