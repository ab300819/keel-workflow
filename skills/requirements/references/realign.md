# requirements Realign 实例化

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 当前 spec_version

**`req.v5`**（2026-12-24：条目改存记录，01 只剩论述章节与生成区，骨架由 `keel doc new` 建）

## 旧版升到 v5

条目从表格变成记录，不由回扫补：停下，告诉用户项目要先迁移，经同意后执行 `keel migrate`。

已是 v5 就没有差距，不改文件。回扫只由 pipeline 经[握手](../../shared/constraints.md#最小握手协议) `task` 写「回扫需求」委托，不直接对用户开放。

返回 yaml-summary-v1，`details` 为 `{from_spec, to_spec}`。
