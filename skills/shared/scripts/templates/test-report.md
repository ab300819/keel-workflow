---
spec_version: test-report.v1
requirement: {requirement}
generated_at: {date}
---
# 测试报告

<!-- keel:generated begin metrics -->
（由工具生成）
<!-- keel:generated end metrics -->

<!-- keel:section 执行摘要 required -->
## 执行摘要
<执行模式与命令；总数、通过、失败、跳过、通过率；代码覆盖率（可用时）；耗时>

<!-- keel:section 分层结果 required -->
## 分层结果
<按单元、集成、端到端分别列：用例、状态、耗时；没跑的层写原因>

<!-- keel:section 失败详情 optional -->
## 失败详情
<有失败才写，每个失败一条：测试文件与行号、关联的 AC、错误信息、建议>

<!-- keel:section 追溯验证结果 optional -->
## 追溯验证结果
<要求追溯时才写：每条行为型 AC 的关联测试、是否全部通过；文档有而代码没有的用例；孤立测试>

<!-- keel:section 覆盖范围 optional -->
## 覆盖范围
<按变更选测时才写：比较基线、变更文件、匹配到的测试、没有测试覆盖的变更>

<!-- keel:section 建议 required -->
## 建议
<下一步修什么、补什么；没有写「无」>
