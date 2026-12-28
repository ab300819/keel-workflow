# 规范回扫（realign）

keel 的产物模板升级后，让还在用的文档按新模板补齐结构。只补结构差距，不改业务内容，不作废已有的证据；没做完的卡续做不归这里。

用户可以要求整仓回扫，也可以限定路径，或由功能流程按 F、bugfix 按 BUG 定向对齐。文档健康检查另见[健康回扫](realign-scope-health.md)。

## 步骤

1. **看差距**：跑 `python3 <pipeline_dir>/scripts/health-lint.py --report drift --target <项目根>`（只读，输出见[查询模式](health-lint-implementation.md#查询模式)）。

   | 状态 | 处理 |
   |---|---|
   | `current` | 没有差距 |
   | `drift` | 按产物所属 skill 的 `references/realign.md` 里的升级说明补 |
   | `legacy`（没有有效的 `spec_version`） | 旧产物，交 retrofit |
   | `ahead`（产物比本机插件新） | 停下，提示先升级插件 |

2. **旧台账先迁移**：见[台账迁移](#台账迁移)。
3. **列差距并确认**：只预览的到此为止，不写任何文件。规范新增的必填章节可以直接补；结构要重组的，展示前后对照，逐项请用户确认。
4. **补齐**：工作区要先洁净。委托产物所属的 skill，握手 `task` 写明阶段、「回扫」和范围，依次是「回扫需求」「设计，回扫设计」「用例设计，回扫用例」「拆任务，回扫任务」「回扫开发，全部已完成任务」（定向时「回扫开发 T-3」）「回扫暂缓项」「回扫基线」；没有对应差距的跳过。每个 skill 的改动单独提交，说明写进提交信息。
5. **复查**：再跑一次第 1 步，没有新差距就结束，向用户汇总补了哪些。

无法提问时不自行回扫，须明确要求。

### 台账迁移

没有 `docs/devdocs/records/meta.json`，而有旧的 01–05、`state/` 或 `backlog.md`：先迁移，再补其他差距。没迁移的项目里，写命令和 `next`、`trace` 都会停下提示迁移，`list` 不读旧表格。

迁移委托 retrofit，握手 task 写「版本迁移」，做法见[版本迁移](../../retrofit/references/version-migration.md)。用户可以选[先接入、后迁移](../../retrofit/references/version-migration.md#先接入后迁移)，选了就不算没迁移。只预览时停在 `keel migrate --draft`。写入按 [ledger/state-writers](../../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)，无权时交回派你的会话，迁移完成前不继续。

## 升级提示

pipeline 现场检查后跑一次第 1 步的 drift 报告，有 `drift` 或 `legacy` 就提示一行「有 N 份文档是旧模板，要不要按新模板补齐」，不阻塞路由；用户这次说不补，本会话内不再提。

## spec_version 规则

- 按产物模板版本，与插件版本无关，如 `design.v4`。
- 产物必填章节、字段、结构或校验规则变了才升；文案、步骤顺序、链接不升。
- 当前值写在各 skill 的 `references/realign.md`「当前 spec_version」一节，同一文件写旧版怎么补到当前版；升版本时两处和模板一起改。

## 与 retrofit 的边界

看产物有没有有效的 `spec_version`：有的归这里；没有的，以及第一次接入 keel 的项目，归 retrofit。

`docs/codebase-insight.md` 有自己的失效判据（[缓存机制](../../retrofit/references/codebase-insight.md#缓存机制)），drift 报告会单列它的 `schema_version`，但不在这里补，重扫即可。
