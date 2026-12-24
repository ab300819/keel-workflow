# 用例设计回扫

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 当前 spec_version

**`test.v3`**（用例改存记录，03 只剩论述章节与生成区，骨架由 `keel doc new` 建）

## 旧版升到 v3

用例从表格变成记录，不由回扫补：停下，告诉用户项目要先迁移，经同意后执行 `keel migrate`。

已是 v3 就没有差距，不改文件。缺用例看 `keel trace`，按[用例设计](case-design.md)补，不算回扫。

返回 yaml-summary-v1，`details` 为 `{from_spec, to_spec}`。
