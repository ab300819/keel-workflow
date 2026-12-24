# 轻量入口

用户直接给出任务定义和验收标准，还没有卡时用。一次写好目标、需求、验收标准和卡，然后按单任务做，不要求先有 01、02 和用例。命令均为 `.keel/bin/keel …`。

## 进入条件

- 输入里没有 T、F、REQ 指定符，而是具体任务的描述，就走这里。既像指定符又像描述时，⚠️ 问一次走哪条，⛔ 不猜。「把剩下的都跑完」是批量意图，不走这里。
- 缺验收标准时 ⚠️ 必须确认：请用户补上，或改用 `/dev-flow`（不留追溯）；没有答复就不写入。
- 当前要在需求分支上，不在就先[开始需求](../../shared/constraints.md#需求随分支走)。

## 写入

先看代码，弄清涉及哪些文件、现在的行为，再一次写入。有一条不合格就整组不写，按提示改完重跑。

```bash
.keel/bin/keel add <<'EOF'
[
  {"kind": "goal", "ref": "@g", "title": "读者能导出自己的借阅记录", "priority": "P1", "origin": "用户口述"},
  {"kind": "req", "ref": "@r", "goal": "@g", "type": "功能", "title": "把借阅记录导出为 CSV", "actor": "读者",
   "steps": [{"text": "读者要求导出自己的借阅记录"}, {"text": "系统生成 CSV 并开始下载"}]},
  {"kind": "ac", "ref": "@ok", "req": "@r", "condition": "当读者导出借阅记录时", "subject": "系统", "response": "下载一个 CSV，每行一条借阅，含书名、借出日期和归还日期", "verify": "接口测试：准备 3 条借阅记录，核对行数和三列的值"},
  {"kind": "ac", "ref": "@empty", "req": "@r", "condition": "当读者没有借阅记录时", "subject": "系统", "response": "下载只有表头的 CSV", "verify": "接口测试：用新读者导出，核对只有一行表头"},
  {"kind": "task", "title": "借阅记录导出为 CSV", "refs": ["@ok", "@empty"], "layer": "接口层", "review_profile": "guarded",
   "description": "简短契约（轻量入口）：加 GET /loans/export，输入是当前登录的读者；输出 UTF-8 带 BOM 的 CSV，按借出日期倒序；边界：没有记录时只有表头，书名含逗号或引号时按 CSV 规则转义；异常：未登录返回 401",
   "files": ["src/api/loans.ts", "src/loans/export.ts"],
   "steps": ["写接口测试，确认失败", "实现导出，测试通过"]}
]
EOF
```

- 命令按顺序输出新编号，用最后那个 `T-N` 走单任务。
- **已有合适的目标或需求**时不新建：先看 `list goal`、`list req`，`goal`、`req` 直接写已有编号。
- `why` 写用户说过的理由，没说就不写，⛔ 不编造。AC 的写法见 [AC 质量检查](../../requirements/references/ac-quality-rubric.md#写完逐条过)。
- **简短契约**写进卡的 `description`，以「简短契约（轻量入口）：」开头，后续检查靠它认出轻量入口；接着写输入、输出、边界、异常。没有 02 和用例，写测试和组审查都以它和 AC 为准。
- `review_profile` 不低于 guarded：缺设计和用例，属于拿不准的情形；命中 audit 信号照常升档。`layer` 如实填，其余字段见[拆任务 § 写入](../../system-design/references/task-breakdown.md#写入)。

## 后续

| 环节 | 表现 |
|------|------|
| `keel trace` | 报「没有用例」，[不算缺口](../../verify/references/consistency.md#轻量模式)。用户要补时交 verify（用例设计），写法不变 |
| 开发就绪 | 不单独做；要做时按[轻量模式](../../verify/references/consistency.md#轻量模式)查 |
| 组审查 | 卡在它所属 F 的组里，照常做 |
| 里程碑 | 新建的目标没有里程碑，不构成段边界；挂到已有目标下时随那个目标 |
| 收尾 | 01 还没建时 `req close` 不拦；要补背景和范围，用 `doc new requirements` |
