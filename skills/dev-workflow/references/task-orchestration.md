# 多任务编排

批量执行、依赖解析、断点续做的完整规范。

## 目录

- 1. 批量指定符解析
- 2. 依赖解析
- 3. 断点续做状态机
- 4. 多任务执行循环

## 1. 批量指定符解析

### 语法

```
/dev-workflow T-03                # 单任务（现有行为）
/dev-workflow T-01~T-05           # 范围
/dev-workflow T-01,T-03,T-07      # 枚举
/dev-workflow F-001               # 按目标（通过 关联需求 字段反查）
/dev-workflow REQ-001             # 按需求条目（同上，兼容存量 US-001）
/dev-workflow --all               # 所有待开发任务
/dev-workflow "<任务定义> + <验收标准>"              # 轻量入口(自然语言;显式写法 --inline "<任务>" --ac "<AC>"):物化 stub 后转单任务
```

### 解析流程

```
1. 读取 docs/devdocs/04-dev-tasks*.md（任务定义）与生成区或 `.keel/bin/keel task list`（状态）
2. 识别指定符类型
   ├── T-XX          → 直接使用
   ├── T-XX~T-YY     → 展开范围内所有任务 ID
   ├── T-XX,T-YY,... → 拆分为任务 ID 列表
   ├── F-XXX         → 扫描所有任务的 关联需求 字段，匹配 F-XXX
   ├── REQ-XXX / 存量 US-XXX → 先从 01（含分册）取该条目的 AC，再按条目号或所属 AC 号整词匹配任务的关联需求，按任务 ID 去重
   ├── --all / 批量意图（「把剩下的都跑完」「全部跑完」这类不含具体任务定义的说法）
   │                 → 收集所有 状态∈{待开发,进行中} 的任务（dev 执行跳过 review_pending，不重跑；review_pending 由 /verify --review-drain 专门收集）
   └── 无指定符、且给出了具体任务定义的描述 / --inline → 不读 04 指定符;按 [inline-entry.md](inline-entry.md) 物化 01 AC 条目 + 04 任务条目
                       (缺验收标准 ⚠️ 必须确认:补验收标准或转 /dev-flow),物化得到 T-XX 后转单任务路径(与现有 T-XX 行为一致)
3. 返回去重后的任务 ID 列表
```

⛔ **不接受 `M-XXX` 指定符。** 里程碑是逻辑组织概念，不是执行单元（见 [`M` 标识登记](../../shared/constraints.md)）。要跑某段就按它的 `F-XXX` 或 `T-XX` 范围指定。

### 验证规则

- 任务 ID 不存在 → 报错，列出无效 ID
- 范围 `T-XX~T-YY` 中 XX > YY → 报错
- F-XXX / REQ-XXX / US-XXX 无匹配任务 → 警告，确认是否继续
- 结果为空 → 报错终止

## 1.5 里程碑分段（可选）

> 仅当 `01-requirements.md` §2 目标表存在「归属里程碑」列**且有非 `—` 值**时生效。整列 `—` 或无该列 → **不分段，后续流程与无里程碑时完全一致**。

### 为什么要分段

F 全做完、单测全过，但连起来用全是问题——**点没问题不代表线没问题**。分段的唯一目的是：做完一段停下来，让用户实际用一遍，尽早暴露集成问题。

### 分段算法

```
1. 读 01 §2「归属里程碑」列，建 F → M 映射
2. 队列中每个任务经「关联需求」的 F 反查 M（任务卡 ⛔ 不写 M，避免第二个权威源）
3. 按 M 出现顺序切段；一段 = 该 M 的任务 + 它们的全部传递依赖（复用 §2 自动补充前置依赖）
4. 拿不到 M 的任务（CON-only、inline、无 F）⛔ 不自己构成段边界
   └── 被某段闭包捞进去 → 就在那段跑；没被任何段捞到 → 按全局拓扑正常排，不触发停点
```

### 停点触发条件（三条全满足）

| 条件 | 不满足时 |
|---|---|
| 该 M 的**全部**任务都在本次队列中 | ⛔ 不触发停点，正常继续。按 `T-xx` / `F-xxx` 只跑了 M 一部分是合法用法，下次补齐时再停 |
| 这些任务的**实现执行**都已结束 | 继续执行 |
| 本次是分段执行（存在非 `—` 的归属） | 不分段项目无停点 |

⛔ **「实现执行结束」⛔ 不等于任务状态「已完成」。** fast/guarded 任务实现完成后状态是 `review_pending`，drain 在批末——若段末要求状态全「已完成」，会与批末 drain 互相等待死锁。段末只看实现执行是否结束。

### 跨 M 反向依赖 = 划分错误

M1 的任务依赖 M2 的任务时，M1 的闭包会把 M2 的任务提前捞走；极端情况 M2 去重后队列为空，它的验收门直接消失。

⛔ **不自动兜底**。M 是人按需求规模划的产品切片，出现反向依赖说明切错了。由 `/verify --readiness` 检出并要求用户重划（见 verify D5）。执行期若仍检出，⚠️ 必须确认：调整划分 / 合并这两段 / 明确接受（本次不分段执行）。

## 2. 依赖解析

### 拓扑排序算法

```
输入：目标任务 ID 列表
输出：按依赖顺序排列的执行队列

1. 从目标任务列表出发，递归收集所有 依赖 引用的任务（依赖与状态读生成区或 `.keel/bin/keel task list --fields id,status,depends_on`）
2. 对每个依赖任务：
   ├── 状态=已完成 → 跳过，不加入执行队列
   ├── 状态=进行中 → 标记为警告
   └── 状态=待开发 → 加入执行队列
3. 构建 DAG（有向无环图）
4. 拓扑排序得到执行顺序
5. 检测循环 → 有循环则报错终止
```

### 错误处理

| 情况 | 处理 |
|------|------|
| 循环依赖 | 报错，列出循环路径（如 T-03 → T-05 → T-03），终止 |
| 依赖任务不存在 | 报错，列出缺失任务 ID，终止（写入时 K5 已拒绝不存在的依赖，读到即说明状态被绕开改过） |
| 依赖任务"进行中" | 交互模式：AskUserQuestion："任务 T-XX 状态为进行中，选择：先完成该依赖 / 跳过 / 终止"；`--headless` 模式：fail-fast，报告阻塞链 |
| 依赖任务"已完成" | 跳过，不加入执行队列 |

### 自动补充前置依赖

用户指定 `T-05` 但 T-05 依赖 T-03、T-04 且未完成时：

```
用户请求: T-05
依赖分析: T-05 → T-03（待开发）、T-04（待开发）
实际执行队列: [T-03, T-04, T-05]
提示用户: "T-05 依赖 T-03、T-04（未完成），已自动加入执行队列"
```

### 累积风险传播闸(review_pending)

上游任务处于 `review_pending` 时限制下游传播半径:
- 下游**仅允许低风险叶子任务(fast)**继续;
- 下游一旦触及公共 API / schema / 迁移 / 权限 / 安全 / 跨模块契约 → **进入前强制先 `/verify --review-drain`**;
- 硬阈值:`pending 数 ≤ 3 视为可接受;> 3(≥4)/ 依赖深度 > 1 / sprint 关闭前必须 = 0`;
- 超数量 / 依赖深度 / `due` 超期 → **强制 drain**(不静默升 audit)。台账 `due` 超期判定:有 sprint→sprint close 时;无 sprint→`当前日期 > due` 或 `pending 数 > 3` 任一。

### 执行期 review_profile 复核(只升不降)
dev-workflow 执行某任务前,按实际改动复核 /dev-tasks 风险分类器的信号,命中高于当前档的信号即**升档**(fast→guarded→audit),并在该任务交付报告写明命中的信号与实测依据;**降档须显式 `--review-profile` 并经 keel 登记 `profile_downgrade_reason`**（命令见 [SKILL.md § 任务台账](../SKILL.md#任务台账流程状态的唯一载体)）(由 Step 1.5 复核与 batch 报告消费,不得无人复核)。风险信号清单 SSOT 见 /dev-tasks。

## 3. 断点续做状态机

**Step 0（仅分段执行）：里程碑验收门**

```
Step 0: 读 01-requirements.md §2.5 里程碑表的「验收状态」列
        ├── 待执行任务所属 M 的前序段非 ✅ 已验证 → ⛔ 禁止继续
        │   恢复方式：先完成前序段的人工验证（重跑该段的段末停点），
        │             或用户明确表示该段已验过（据此写 ✅）
        └── 前序段均 ✅ / 本次不分段 → Step 1
```

⛔ **不得只按任务状态判断能否继续。** 「该段任务全已完成」≠「该段已通过人工验证」——续做时若只跳过已完成任务直接进下一段，这个门就被绕过了，整套机制归零。

⛔ **验收状态只读 01，⛔ 不读检查点文件。** 检查点是批次内的临时执行状态，批次结束即失去权威性；人工验证是跨批次的持久事实，住在 01 §2.5。

每个任务开始前执行以下 6 步检测流水线（Step 1 / 1.5 / 2 / 3 / 4 / 5）：

```
Step 1: 文档状态检测
        ├── 读该任务的状态（生成区或 `.keel/bin/keel task get <id>`）
        ├── 已完成 → Step 1.5（验证证据复核）
        └── 进行中 / 待开发 → Step 2

Step 1.5: 证据复核（存在完成痕迹的任务均进入此步：Step 1 判为"已完成"或 Step 2 检出 code+doc 双提交）
        ├── [A] AC 完备性表可复核（S8 产物，存于任务记录或 Commit 1 附加信息）
        ├── [B] 关联测试存在且 skipped/todo=0（除显式豁免）
        ├── [C] trace 矩阵作为索引按需维护——缺失不阻塞放行,记 trace_pending 供后续 /sync 增量补齐(不再是提交前阻塞门)
        ├── [D1] 对抗式验证 Phase 1~3 证据：**audit 任务**须有 Phase 1~3 综合报告；缺失 → `INT_UNRESOLVED`。fast/guarded 的延后内审由 [F] review_pending + drain 覆盖，不在 [D1] 判定。
        ├── [D2] Phase 4 外部对抗审查证据：**audit 任务**必须 `ext_review_state=EXT_REVIEWED` 且 L2 yaml（`audit/<T-XX>-external-review.yaml`）可读；L2 缺失或不可读 → `EXT_UNRESOLVED`（L1 台账字段由 L2 派生无需独立校验；L3 原始输出为可选调试 artifact，不参与门禁）；fast/guarded 不在 [D2] 判定（其延后外审经 [F] review_pending + drain 闭合）。
        ├── [E] 后置测试证据（任一即可）：单任务为 `/test-run --affected` 执行记录（affected 无匹配时回退 `--trace`）；批量为批次级 `/test-run --trace` 执行记录；若任务状态有 `skip_trace_reason` 且补跑未完成 → `postcheck_pending`
        ├── [F] review_pending 检测:任务状态 `pending_reason: deferred-*` 且无对应 drain verdict → 任务仍是 `review_pending`,不得跳过
        ├── A~F 全部可复核(含 [F] 无未清 review_pending)（[D1] `INT_REVIEWED` ∧ [D2] `EXT_REVIEWED` 或均未触发）→ 跳过该任务
        └── 任一不可复核 → 进入"复核续做"（续做信号表对应 pending/state 之一）
            └── 旧任务迁移（前版本完成，A/D1/D2/E 产物不存在）→ AskUserQuestion：复核续做 / 豁免（登记原因） / 终止

Step 2: 提交检测（任务状态非"已完成"时的兜底）
        ├── 读任务状态的 `commits`（`.keel/bin/keel task get <id>`；代码仓的 commit 标题不带 T-XX，⛔ 不靠 grep 提交信息找任务）
        ├── 已有 `commits`（Commit 1 已登记）→ ⚠️ 不直接跳过，进入 Step 1.5 证据复核路径
        ├── 无 `commits`，但 `git log -- <任务卡列出的文件>` 有晚于任务卡创建的提交
        │     → ⚠️ 必须确认该提交属于本任务；确认后**先走 Step 1.5 证据复核**（提交归属 ≠ 已过门控），
        │       复核通过才标 docs_only_pending 补文档同步（`.keel/bin/keel task commit` 补登 + /sync + Commit 2），不通过按复核续做
        │     （`shell` 拓扑另可用外壳仓 `git log --grep="T-XX"`，见 protocol.md §6.3）
        └── 无提交 → Step 3

Step 3: 工作区检测
        ├── git status --porcelain + git diff --name-only
        ├── 本批待 Commit 2 的 `docs/devdocs/state/` 改动不算变更，见 [原子提交规则 · 洁净校验](#原子提交规则)
        ├── 无变更 → 全新任务，正常开始
        └── 有变更 → Step 4

Step 4: 变更归属判定
        ├── 对比任务 涉及文件 字段与 git status 文件列表（`docs/devdocs/state/` 同 Step 3 处理）
        ├── 变更属于当前任务 → 续做模式（见下方信号表）
        └── 变更不属于当前任务 → Step 5

Step 5: 工作区决策
        ├── --headless 模式：fail-fast（无人值守要求洁净工作区）
        └── 交互模式：AskUserQuestion:
            "检测到不相关未提交变更：[文件列表]"
            选项："暂存(stash)后继续" / "忽略继续" / "终止"
```

握手 `workspace_context.mode` 不是 `inline` 时状态检测扩为五重，详见 [../../workspace-topology/references/protocol.md](../../workspace-topology/references/protocol.md)：「工作区」维遍历 N+1 个仓，「Git 历史」维收紧为「外壳仓存在带该 T-XX 的 commit **且** body 记录的子模块 SHA 与当前指针一致」，新增第五维「指针一致性」（不一致 → 进 Step 1.5 证据复核不直接跳过）。**Step 1.5 证据复核（A/B/C/D1/D2/E）不变**——与仓库拓扑无关。

`mode` 不是 `inline` 时「工作区」维的遍历：

```bash
git status --porcelain                                    # 外壳仓
for p in <workspace_context.code_roots[].path>; do git -C "$p" status --porcelain; done
```

**外壳仓输出需排除 gitlink 条目**：路径恰好等于某个 code_root 解析出的 path 的条目（如 ` M chiaki-ng`）不算外壳仓自身的「不相关变更」——它代表的信号已被上面 `for` 循环对该 code_root 的独立扫描覆盖，指针是否漂移则由 `submodule/pointer-drift` health rule 负责；判据、成因见 [../../workspace-topology/references/protocol.md § 7 工作区洁净检查](../../workspace-topology/references/protocol.md#7-工作区洁净检查gitlink-排除)。

排除 gitlink 条目后，任一仓有不相关变更 → 按现有 AskUserQuestion（stash / 忽略 / 终止）处理，**提示文案须标明是哪个仓**；**gitlink 条目本身不进入这个三选一，尤其不得提供 stash 选项**（理由同上指针）。

### 续做模式信号表

| 检测信号 | 已完成步骤 | 续做起点 | 续做 Agent |
|----------|-----------|---------|-----------|
| 无骨架、无测试文件 | — | S2 骨架生成 | Test Agent |
| 骨架文件存在 + 测试 skip/todo | 骨架生成 | S4 编写断言 | Test Agent |
| 测试有断言且全部失败 + 无实现 | Test Agent 完成 | S5 红色验证 | 编排器 |
| 测试失败 + 有部分实现 | 红色验证完成 | S6 实现 | Impl Agent |
| 测试通过 + 未通过完成检查 | Impl Agent 完成 | S8 AC 验证 | 编排器 |
| 验证 Blocker 未修（实现类） | 验证完成 | 修复 Blocker | Impl Agent |
| 验证 Blocker 未修（测试类：测试文件被修改/测试缺陷） | 验证完成 | 修复测试 | 编排器→AskUserQuestion→Test Agent |
| 代码提交完成 + 无文档提交（`docs_only_pending`） | 代码提交 | 文档同步 | 编排器 |
| 执行者模式的中断 | 见 [executor-mode.md § 断点续做](executor-mode.md#断点续做) | — | 执行者 |
| 本批代码已提交、`state/` 有未提交改动、批末 Commit 2 未做 | 逐任务代码提交 | 批末同步（/sync + Commit 2） | 编排器 |
| 任务状态=已完成但 AC 表不可复核（`verification_pending`） | 代码/文档均已提交 | S8 重跑 AC 完备性 | 编排器 |
| 任务状态=已完成但 trace 未同步（`trace_pending`） | 代码/文档均已提交 | `/sync` 重跑 + trace 校验 | 编排器 |
| audit 任务缺 S9 Phase 1~3 综合报告（`INT_UNRESOLVED`） | 代码/文档均已提交 | 对抗式验证 Phase 1~3 补跑 | 编排器 |
| 单任务 `--skip-trace` 后未补跑后置测试（`postcheck_pending`） | 代码/文档均已提交 | `/test-run --affected` 或 `--trace` 补跑 | 编排器 |
| 旧任务（AC 表不存在，前版本完成） | 全量历史 | AskUserQuestion：复核 / 豁免 / 终止 | 编排器 |
| fast/guarded 延后审查未 drain(`review_pending`,台账 `pending_reason: deferred-*`) | 代码已提交 | `/verify --review-drain` 集中清审 | verify(编排器调度) |
| 段内任务全部完成但该段未经人工验证（`milestone_pending`）| 该段实现执行结束 | 重跑该段**段末停点**（⛔ 不重跑任务）| 编排器 |

### Phase 4 状态在批量编排中的处理

批量编排器在每 audit 任务完成 inline Phase 4 后读取 `ext_review_state`，任一非 `EXT_REVIEWED` → 该 audit 任务进入 `Step 1.5 [D2]` 拦截。fast/guarded 任务不在此判定，其延后外审经 [F] 闭合。Phase 4 状态字段定义、真值表见 [verification-flow.md](verification-flow.md)。

### Realign 与续做的边界（重要）

**realign（规范升级回扫）不是续做信号**。

- 续做 = execution resume（流程中断未闭环），由本表 5 步检测触发
- realign = policy re-evaluation（规范升级后对已完成产物查漏补缺），由用户显式 `--realign` 触发
- `schema_drift`（产物 spec_version 落后当前常量）**不得**作为 Step 1.5 的证据复核失败判据，也**不得**并入上表的续做信号
- Step 1.5 `A~E 全部可复核` 通过后 → 正常放行（即便 spec_version 落后）；只有用户显式 `--realign` 才进入独立的 realign 子流程
- realign 子流程保留原完成证据（AC 表 / 内审 / Phase 4 外审 / 测试），仅追加差距补齐与 `Realigned-From` 尾注

详见 [realign.md](realign.md)（policy re-evaluation 子流程）。

### review_pending 被新需求覆盖
**禁止原地覆盖**。新需求触及同一 `review_pending` 任务 → 要么先 `/verify --review-drain`(转已完成或 fix-forward)再改,要么创建依赖/替代任务并保留原 pending 审查链路(原 `batch` 不丢)。

### 续做模式行为

进入续做模式后：

```
1. 输出续做报告：
   "任务 T-XX 检测到中断点：[已完成步骤]，将从 [续做起点] 继续"
2. 跳过已完成的步骤
3. 从续做起点开始执行标准工作流
4. 后续步骤与正常流程一致
```

## 4. 多任务执行循环

### 主循环流程

```
┌─ 初始化 ──────────────────────────────────────┐
│  1. 解析批量指定符 → 任务 ID 列表             │
│  2. 依赖解析 + 拓扑排序 → 执行队列            │
│  2.5 里程碑分段（§1.5；无归属列则跳过，单段）  │
│  3. TodoWrite 初始化全部任务                   │
└──────────────────────────────────────────────┘
          │
          ▼
╔═ 里程碑段循环（无分段时只有一段，行为不变）════╗
          │
          ▼
┌─ 逐任务循环（双 Agent 模型）────────────────────┐
│  1. 断点检测 → 跳过 / 续做 / 全新              │
│  2. 启动 Test Agent（Task tool）                │
│     ├── 输入：系统设计+测试用例+需求            │
│     └── 产出：接口骨架 + 测试文件               │
│  3. 红色验证（编排器执行）                      │
│     ├── 运行测试 → 确认全部失败                 │
│     ├── 意外通过 → ⛔ 检查测试有效性            │
│     └── 例外：move 档 / 表征测试应全绿          │
│  4. 启动 Impl Agent（Task tool）                │
│     ├── 输入：系统设计+测试文件+骨架            │
│     ├── 实现代码使测试通过                      │
│     └── 退出条件：所有测试通过                   │
│  5. 编排器处理 Impl Agent 结果                  │
│     ├── 成功 → 继续                            │
│     ├── 测试缺陷 → AskUserQuestion 确认        │
│     └── 失败 → 交互：询问 / headless：终止      │
│  6. 完成检查(S8)+ 质量地板 5 条 + 前置验证(guarded/audit 跑 /verify --impl)│
│  6.5 独立审查分支(按 review_profile):                       │
│     ├── audit → Phase 1~3 + Phase 4 inline fail-fast,审过才提交 │
│     └── fast/guarded → 跳过 inline 独立审查(延后)             │
│  6.9 Commit 1(纯代码)+ .keel/bin/keel task commit 登记提交      │
│  7. .keel/bin/keel task set 状态:audit→已完成;fast/guarded→review_pending + batch/due/pending_reason│
│  8. （/sync 不逐任务跑，移到批末）              │
│  9. 批末一次 /sync + Commit 2（见下方「批末」） │
│ 10. 洁净校验 + 写检查点                         │
│     └── docs/devdocs/ 以外有未提交变更 → 报错   │
│ 11. TodoWrite 标记任务完成                       │
│ 12. → 下一任务                                  │
└──────────────────────────────────────────────────┘
          │
          ▼
┌─ 里程碑段末停点（仅分段执行；§1.5 三条件全满足）─┐
│  ⛔ 不跑额外自动测试、⛔ 不提前 drain            │
│  1. 打印该 M 的目标句 + 涉及的 F + 怎么进去用    │
│  2. ⚠️ 必须确认：请实际使用一遍                  │
│     ├── 交互：AskUserQuestion「能用 / 有问题」   │
│     └── headless：⛔ 不等人 → 写检查点           │
│         01 §2.5 保持 ⏳ 待验证，                 │
│         停止后续段，返回 partial + 待确认事项    │
│  3. 「有问题」→ 见下方「段末问题处理」            │
│  4. 「能用」→ 写 01 §2.5 验收状态 = ✅ 已验证    │
│     （随本段批末 Commit 2 提交）→ 进入下一段     │
│     ⛔ 窄写入：仅该 M 的验收状态单元格，          │
│        01 其余内容一律不动                       │
└──────────────────────────────────────────────────┘
          │
          ▼
┌─ 批末（批 = 一个里程碑段；不分段即整次运行）────┐
│  ≠ 上下文压缩的「每 3 个任务」进度摘要          │
│  段末停点之后执行；headless 停下返回前同样执行    │
│  1. /sync                                        │
│  2. Commit 2: 文档提交（本批各任务状态+追踪）    │
│     └── git add [文档文件] && git commit         │
│  3. 全洁净校验：git status --porcelain 非空 → 报错│
└──────────────────────────────────────────────────┘
          │
          ▼
╚═ 段循环结束（所有段验收通过）═══════════════════╝
          │
          ▼
┌─ 后置测试校验 ──────────────────────────────────┐
│  触发条件：至少 1 个任务成功完成                  │
│  执行：                                          │
│  ├── 批量模式：/test-run --trace（全量+追溯） │
│  ├── 单任务模式：/test-run --affected         │
│  │    └── affected 无匹配 → 回退 /test-run --trace │
│  └── --skip-trace="<原因>" → 跳过并经 keel 登记   │
│  结果处理：                                      │
│  ├── 全部通过 → 记录到执行报告                   │
│  └── 有失败 →                                    │
│      ├── 交互模式：AskUserQuestion 询问修复/跳过  │
│      └── --headless：记录警告到交付报告           │
│  注意：不回滚已提交任务（已原子提交）             │
└──────────────────────────────────────────────────┘
          │
          ▼
┌─ batch/sprint review drain ─────────────────────────────────┐
│  触发:批量跑完编排器宣告完成前自动 drain;或传播闸跳闸强制 drain │
│  执行:/verify --review-drain 收集本批 review_pending 集中清审 │
│  结果:按 verification-flow.md 的 drain 失败矩阵处理           │
│  headless:自动 drain(不"告警"等人);drain 失败→fail-fast 输出续做命令 │
└──────────────────────────────────────────────────────────────┘
          │
          ▼
┌─ 完成汇总 ──────────────────────────────────┐
│  输出批量执行报告：                          │
│  - 已完成任务列表                            │
│  - 跳过任务列表（已完成 / 用户跳过）         │
│  - 失败任务列表（如有）                      │
│  - 全量测试结果                              │
└──────────────────────────────────────────────┘
```

### 段末停点的呈现与问题处理

#### 停下来给用户什么

```text
M-001 已完成实现：<01 §2.5 的目标句原文>

包含目标：F-001 用户注册、F-003 登录态保持
怎么用：<启动命令 / 入口 URL / 操作起点>

请实际走一遍这个过程，然后告诉我结果。
```

⛔ **不要罗列 AC 让用户逐条打勾。** 逐点验正是这个停点要取代的东西——目标句描述的是一条线，用户要走的也是那条线。

#### 段末问题处理

用户用自然语言描述问题，**⛔ 全程不需要敲任何命令**。编排器按下表处理：

| 用户说的 | 处理 |
|---|---|
| 阻断本 M 目标的问题 | **默认阻断**：修复后**回到本段重新人工验证**。⛔ 不得因为它挂得上已有 `F`/`AC` 就 park 放行——**能挂编号 ≠ 该暂缓** |
| 不阻断、但确实是缺陷 | 挂得上已有 `F`/`AC` → 按该编号 park；用户明说「先放着」才走这条 |
| 用起来才想到的新需求 | `source_id` = 当前 `M-XXX` 入池（见下方「新想法承接」）|

**阻不阻断谁说了算**：

⚠️ 必须确认：**编排器先给出判断和理由，再由用户拍板**。

```text
「导出的 CSV 中文乱码」
  我的判断：不阻断。M-001 的目标是「能注册登录并看到清单」，
  导出不在这条线上，可以入池后续处理。
  你的意见？（阻断 / 入池 / 你有别的看法）
```

⛔ 不是干问（用户没有上下文无从判断），⛔ 也不是编排器自己决定（把该返工的判成 park，这个停点就白加了）。
恢复方式：用户选「阻断」→ 修复后回本段重验；选「入池」→ park 后进入下一段。
`--headless` 下无人可问：**输出判断与理由，保留默认阻断**，返回 `partial`，⛔ 不得把自己的意见当成用户批准。

#### 新想法承接（不污染主线上下文）

| 情况 | 做法 |
|---|---|
| 挂得上已有 `F`/`AC` | 直接 park 到该编号（`.keel/bin/keel backlog park <编号> --note "<一句话>" --by dev-workflow`）。⛔ 不起子代理——主线本来就有这个上下文，摸查是浪费 |
| 挂不上的新需求 | 起**一个**子代理去摸查，结果写入 backlog（`source_id` = 当前 `M-XXX`）|

**子代理摸查的深度（第一档，只记上下文）**：

- ✅ 现有代码/文档里有没有相关的东西、跟哪个 F 沾边、大概碰几个文件
- ⛔ **不做**影响面分析、接口设计、与现有设计的冲突判定——那是真要做时的事。摸深了，等到真做时代码已经变了，白摸

**时机**：**说出即处理**，⛔ 不攒到段末统一做。攒起来会让「说出到段末」之间的上下文悬空，中断即丢——而不打断、不丢失正是这套机制的目的。子代理后台跑，主线继续执行任务。

**落点**：先 `.keel/bin/keel backlog park <M-XXX> --note "<一句话>" --by dev-workflow` 拿锚点，摸查结果写进该条的详情文件（做法见 [backlog SKILL.md](../../backlog/SKILL.md)）。`source_id` = `M-XXX` 的条目同源第二条**默认追加不再询问**（加 `--append`，见 backlog 门控例外）。

段内（不只段末）用户随口提到新需求时，走同一条路径。

### 上下文压缩策略（批量模式）

编排器无法清掉自己已读入的上下文，每回合都要重读全部历史；会话越长，每回合越贵、一致性越差（[参考](https://www.anthropic.com/engineering/harness-design-long-running-apps)："context anxiety"）。所以靠**换会话**控制，不靠"摘要后继续"：

- 每完成若干任务（默认 3 个，与「批末」Commit 2 无关）输出进度摘要（已完成 / 失败 / 剩余、各任务 commit hash 与状态），写进检查点文件。
- 剩余任务还多时，提示用户在新会话里继续；新会话从台账（`.keel/bin/keel task list`）和检查点续做，不依赖本会话历史。
- 大日志、大快照交给子 Agent 读，只回结论，⛔ 不读进编排器上下文。
- `--headless` 下不能换会话：每次进度摘要照常写检查点，客户端自动压缩后按检查点恢复。

### 原子提交规则

| 规则 | 说明 |
|------|------|
| 每任务独立提交 | 不跨任务合并代码变更 |
| 代码/文档分离 | Commit 1 = 代码，逐任务；Commit 2 = 文档状态更新 + trace 同步结果，批末一次（批量模式与执行者模式的派单方；单任务即一次）。`task commit` 与状态改动逐任务由工具写入 `state/`，等批末一起提交 |
| 洁净校验 | 每任务 Commit 1 后 `docs/devdocs/` 以外洁净（外壳仓 gitlink 条目按 [protocol.md § 7](../../workspace-topology/references/protocol.md#7-工作区洁净检查gitlink-排除) 排除）；批末 Commit 2 后全洁净。工具写入、未提交的 `docs/devdocs/state/` 改动属于本批待做的 Commit 2，⛔ 不算不相关变更（断点检测、启动前洁净校验同此） |
| 提交前检查 | 必须通过完成检查后才能提交 |
| `--single-commit` | 可选参数，将代码+文档合并为单次提交 |

### Commit 消息格式

权威见 [SKILL.md § 提交信息格式](../SKILL.md)，本文不复述模板。⛔ 标题与正文不带 keel 编号，流程状态写任务台账。

### 单任务模式编排

单任务模式（`/dev-workflow T-03`）复用同一编排器-执行器架构：

- 跳过批量解析，直接进入依赖解析
- 依赖解析仍然执行（自动补充前置依赖）
- **依赖扩展后 >1 任务时，自动升级为批量编排**（逐任务子 Agent + 拓扑排序）
- 仅 1 任务时，同样使用双 Agent 模型（Test Agent → 红色验证 → Impl Agent），复用下方子 Agent 协议
- 断点检测由编排器执行，根据续做信号表判定从哪个 Agent 的哪个步骤续做
- **完成后必须调用 `/test-run --affected`** 做受影响测试校验（见上方"后置测试校验"块）；affected 无匹配时回退 `/test-run --trace`；显式关闭须 `--skip-trace="<原因>"` 并经 keel 登记 `skip_trace_reason`

### 批量模式中断处理

| 情况 | 交互模式 | `--headless` 模式 |
|------|----------|-------------------|
| 某任务完成检查失败 | AskUserQuestion：修复/跳过/终止 | 重试 ≤N 次，耗尽则 fail-fast 终止批量 |
| 某任务测试失败 | AskUserQuestion：修复/跳过/终止 | 重试 ≤N 次，耗尽则 fail-fast 终止批量 |
| 用户中断（Ctrl+C） | 保留已提交，变更留在工作区 | 同左 |
| 依赖任务被跳过 | 后续依赖也跳过，警告用户 | N/A（headless 不跳过，直接终止） |

### TodoWrite 集成

批量模式下 TodoWrite 的使用：

```
1. 初始化：将执行队列中所有任务添加为 todo 项
2. 执行中：当前任务标记为 in_progress
3. 完成时：任务标记为 completed
4. 断点续做：读取 TodoWrite 状态辅助判断进度
```

### 检查点文件

批量模式下每任务完成后写入 `docs/devdocs/.batch-checkpoint.json`：

```json
{
  "batch_id": "<ISO-8601 时间戳>",
  "mode": "--headless",
  "total_tasks": 5,
  "completed": [
    {"task": "T-01", "status": "success", "commit1": "abc1234", "commit2": "def5678"},
    {"task": "T-02", "status": "success", "commit1": "111aaaa", "commit2": "222bbbb"}
  ],
  "current": "T-03",
  "remaining": ["T-03", "T-04", "T-05"],
  "current_milestone": "M-001",
  "resume_command": "/dev-workflow T-03~T-05 --headless"
}
```

> `mode` 字段记录原始调用模式（`"--headless"` 或 `"interactive"`），`resume_command` 据此生成——
> 交互批量的续做命令不带 `--headless`，避免意外切换到无人值守模式。

**里程碑字段（仅分段执行时写）**：

| 字段 | 值 | 语义 |
|---|---|---|
| `current_milestone` | `M-XXX` / `null` | 当前所在段，供续做报告说明「停在哪」；不分段时 `null` |

⛔ **验收状态不进检查点。** 它的唯一持久源是 `01-requirements.md` §2.5 的「验收状态」列——检查点是批次内临时状态，把跨批次的人工验证事实放进去，批次一结束就没了权威性，`sync` 归档判据也会落空。

⛔ `resume_command` **不生成 `M-XXX` 指定符**（M 不是执行单元），仍用 `T-xx~T-yy`。段级门由 Step 0 读 01 §2.5「验收状态」把守，不靠命令形状表达。
`normalized_intent` 已约定持久化在同一文件（见 [constraints.md](../../shared/constraints.md) `task/normalized-intent-shape`），新增字段与之并列。

用途：
- 上下文压缩后恢复批量状态（交互和 headless 均受益）
- fail-fast / 会话中断后提供精确续做信息
- 批量完成后生成执行报告的数据源

### 批量执行报告

成功时输出完整报告（commit 表 + 统计 + 全量测试结果），失败时输出中断详情 + 续做命令。

> `--headless` 模式下输出交付报告，详见 [auto-mode.md](auto-mode.md)
> 全量测试报告详见 `docs/devdocs/05-test-report.md`

### 子 Agent 协议（双 Agent 模型）

所有模式（含单任务）统一使用编排器-执行器架构。每个任务产生两个子 Agent 调用，严格按顺序执行：

#### Test Agent 协议

**输入**（编排器 → Test Agent）：

| 字段 | 说明 |
|------|------|
| 任务编号 | T-XX |
| 任务定义 | 从 04-dev-tasks*.md 提取的完整任务块 |
| 关联编号 | F-XXX, AC-XXX, UT-XXX |
| 系统设计 | 02-system-design*.md（接口签名 + 行为契约） |
| 测试用例 | 03-test-*.md（对应 AC 的测试用例定义） |
| 需求文档 | 01-requirements.md |
| 涉及文件 | src/xxx.ts（骨架目标）, tests/xxx.test.ts |
| 决策模式 | `交互` 或 `--headless` |
| 续做起点 | `null` 或 `skeleton_interface`/`skeleton_test`/`red_assertions` |

> ⛔ 信息屏障：Test Agent 禁止读取任何 src/ 下的已有实现文件（骨架除外）

> **inline 分支**(任务 `来源: inline`,见 [inline-entry.md](inline-entry.md)):`系统设计`/`测试用例` 两字段传 `—(inline)`;测试输入约束以 S1.5 Sprint Contract(AC + 当前代码上下文)为准——S1.5 本就是既有步骤,非新机制。`需求文档` 字段照常传 `01-requirements.md`(inline AC 定义于其 Inline stubs 区)。信息屏障不变。
>
> 📝 注释纪律（[`/code-quality` 注释规范](../../code-quality/SKILL.md#注释规范)）：S3 骨架可用纯 AAA 占位（`// Arrange` / `// Act` / `// Assert`，不带来源）；S4 写完断言后必须删除来源记录式注释（"来自 UT-XX / 后置条件 / 行为契约"等）——测试名 + 断言本身表达预期，⛔ 过程来源不进代码（追溯在文档侧）

**输出**（Test Agent → 编排器）：

```yaml
skill: dev-workflow:test-agent
status: success | failed
summary:
  headline: "T-XX 测试代码编写完成，N 个测试用例"
  details:
    task: T-XX
    skeleton_files: [src/services/xxx.ts]
    test_files: [tests/xxx.test.ts]
    test_count: 12
    assertion_sources: [AC-001, AC-002]
blockers: []
output_files: [src/services/xxx.ts, tests/xxx.test.ts]
new_ids: {}
```

#### 红色验证（编排器执行）

Test Agent 成功后，编排器运行测试验证红色状态：

```
1. 记录测试基线（Task 开始前运行一次测试，记录已有失败集合）
2. 运行项目测试命令
3. 验证 Test Agent 新产出的测试全部失败（骨架抛出 Not implemented）
4. 新测试全部失败 + 已有测试无新增失败（相比基线）→ 进入 Impl Agent
5. 新测试意外通过 → ⛔ 异常，测试无效（恢复方式：回到 Test Agent 修复测试）
6. 已有测试出现基线外的新失败 → ⛔ 骨架破坏已有功能（恢复方式：回到 Test Agent 修复骨架）
```

**例外**：`move` 档或表征测试（期望值取自基线）在测试提交上应全绿，第 3~5 步不适用，第 6 步照常；判定见 [execution-flow.md](execution-flow.md) 的「S5 红验（例外）」行。

#### Impl Agent 协议

**输入**（编排器 → Impl Agent）：

| 字段 | 说明 |
|------|------|
| 任务编号 | T-XX |
| 任务定义 | 从 04-dev-tasks*.md 提取的完整任务块（不含测试用例细节） |
| 关联编号 | F-XXX, AC-XXX |
| 系统设计 | 02-system-design*.md（接口签名 + 行为契约） |
| 骨架文件 | Test Agent 产出的接口骨架文件路径 |
| 测试文件 | Test Agent 产出的测试文件路径 |
| 决策模式 | `交互` 或 `--headless` |
| 续做起点 | `null` 或 `green_impl`/`refactored` |
| max_retries | N（默认 3，仅 headless 生效） |

> ⛔ 信息屏障：Impl Agent 禁止读取 03-test-*.md 和 01-requirements.md
> 允许读取：系统设计文档、Test Agent 产出的代码文件、项目现有源码
>
> 📝 注释纪律（[`/code-quality` 注释规范](../../code-quality/SKILL.md#注释规范)）：实现与所有修复循环（S6 绿验重试、S9 Blocker 修复、`/verify --review-drain` fix-forward 修复）中，不得添加解释本轮修改的注释（变更日志式/对审查者说话）；必要注释只写面向未来读者的稳定事实（durable why），本轮变更说明归 commit message

**输出**（Impl Agent → 编排器）：

```yaml
skill: dev-workflow:impl-agent
status: success | failed
summary:
  headline: "T-XX 实现完成，N/N 测试通过"
  details:
    task: T-XX
    test_summary:
      passed: 12
      failed: 0
      coverage: "92%"
    impl_files: [src/services/xxx.ts]
    refactored: true
    test_defects: []  # 疑似测试缺陷列表，非空时触发用户确认
blockers: []
output_files: [src/services/xxx.ts]
new_ids: {}
```

#### 测试代码不可变原则

> ⛔ 禁止继续：Impl Agent 严禁修改 Test Agent 产出的测试代码。测试失败只能通过修改实现代码解决。
> 恢复方式：`git checkout -- <测试文件>` 还原，改回实现代码；确属测试缺陷则走下方「疑似测试缺陷」例外路径。

**例外 — 疑似测试缺陷**：

若 Impl Agent 判断测试代码存在逻辑错误（断言值与行为契约矛盾、测试 setup 不正确等）：

1. Impl Agent 停止实现，在摘要 `test_defects` 中报告缺陷（含测试编号和问题描述）
2. 编排器通过 AskUserQuestion 向用户确认：
   - 选项 A：确认测试有误 → 回退 Test Agent 修复 → 重新红色验证 → 重启 Impl Agent
   - 选项 B：测试正确 → Impl Agent 继续调整实现
   - 选项 C：终止当前任务
3. `--headless` 模式：直接 fail-fast 终止，不自动修改测试

**安全网**：编排器在 Impl Agent 完成后对比测试文件 diff，若测试文件有任何变更 → ⛔ Blocker。

> 交互模式下子 Agent 可通过 AskUserQuestion 与用户交互；headless 模式下由策略自动决策。
> 架构相同，决策方式不同。
