# backlog Realign 实例化

> 共享契约见 [../../pipeline/references/realign.md](../../pipeline/references/realign.md)。

## 当前 spec_version

**`backlog.v4`**（2026-12-24：每条改为项目级记录 `docs/devdocs/records/backlog/BL-<日期>-<短名>.json`，不再生成 `backlog.md`；长说明放 `backlog/<编号>.md`，由工具建）

## 旧版升到 v4

旧条目（`backlog.md`、`state/backlog/`）变成项目级记录，不由回扫补：⛔ 本 skill 不手工迁移，交 pipeline 做[台账迁移](../../pipeline/references/realign.md#台账迁移)。

## Realign 子流程

- 主入口：由 pipeline 的规范回扫编排调度。
- 已是 `backlog.v4` → no-op。
- 详情文件 `backlog/<编号>.md` 只补缺失的「背景」「重新激活条件」章节（标记与标题照 `keel doc check` 的提示），不改业务内容，不改条目状态。
- 输出 yaml-summary-v1 信封（details：`{from_spec, to_spec, scope, entries_affected}`）。
