# 偏差怎么查、怎么写

## 怎么查

| 对象 | 方法 |
|------|------|
| 卡的状态 | `.keel/bin/keel list task --json` 取 `status`、`files`、`commits`。文件在不在、测试过没过与状态对不上 → 「任务状态落后」。以工作区为准，提交记录只作参考 |
| 未提交变更 | `git status` / `git diff`，有就在报告里标出来 |
| 测试 | 有没有用例看 `.keel/bin/keel trace`；跑没跑过看[测试结果](../SKILL.md#工作流程)，没有对应结果写「未核实」。覆盖率取自覆盖率报告 |
| F | 它下面各条 AC 的卡是否都已了结 |
| REQ / AC | 核对 verify（运行与验收）已给出的结论；没有结论列「未验收」 |

## 怎么写

三类偏差：文档有而代码没有、代码有而文档没有、实现与设计不一致。每条写清位置、怎么查的、交给谁。

```markdown
## 偏差汇总

- 任务状态落后：T-5 代码和测试已完成，状态仍是进行中（看了 `files` 与测试报告）→ `/dev-workflow`
- 有未提交变更：T-9 的 `src/cache.ts`
- 代码有而文档没有：`src/utils/validator.ts` → 确认是否需要，补进 02
- 实现与设计不一致：02 写 `createUser(CreateUserDTO) → User`，代码是 `createUser(email, password)` → `/system-design`

## 下一步

1. 先核对 T-5 的状态，用 `/dev-workflow`
2. 统一 createUser 的接口定义，用 `/system-design`
```
