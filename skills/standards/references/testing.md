# 测试规范

编写高质量测试的约束规范，确保测试真正验证行为而非仅仅覆盖代码。

## 核心理念

```
测试的目的不是"覆盖代码"，而是"验证行为"。
测试依据来自需求，不是来自代码。
```

> **⚠️ TDD 红阶段原则**：断言必须来自这张卡的验收依据（AC 的用例、缺陷的复现条件与预期、重构前的既有行为），禁止从实现代码反推测试。分支覆盖分析只补防御性逻辑，不替代需求驱动测试。

### 测试质量金字塔

```
Level 3: 测试有效性 ─ 测试能捕获缺陷（变异得分）, 每个需求有对应测试
Level 2: 断言质量   ─ 禁止弱断言, 验证行为非实现
Level 1: 代码覆盖   ─ 行/分支被执行到 (必要非充分)
```

各层数值见[核心阈值表](#核心阈值表)。

- **测试依据优先级**：需求 / 验收标准 > 接口契约 > 边界条件 > 错误场景 > 代码路径。只看代码路径写出的测试只证明代码被执行过。
- **覆盖率只是必要条件**：没有断言的测试也能拿满覆盖率，变异得分却为零。
- **变异测试原理**：自动改动代码生成变异体（边界 `>`→`>=`、运算符 `+`→`-`、常量、条件取反、删除调用），测试仍通过即变异体存活，说明测试没发现这处缺陷；变异得分 = 被杀死的变异体 / 总变异体。
- **测试代码审查补充**：测试能独立运行、相互无数据依赖、顺序不影响结果；Mock 只用于外部依赖并核对调用参数，避免过度 Mock；测试数据用工厂函数构造。

---

## Constraints

### 核心阈值表

**全仓唯一权威测试质量阈值源**。谓词：**≥ 达标值 = 合规；≥ 最低值且 < 达标值 = [Suggestion]；< 最低值 = [Blocker]，仅当项目产出了覆盖率 / 变异报告且判定引用报告里的数字；没有报告 → [Suggestion]，写明依据**（⛔ 不凭估计的覆盖率判 [Blocker]）。**镜像边界**：agent 侧 references / SKILL 一律**改指针不镜像**；仅**用户侧产物模板**（会复制进用户项目，届时本 skill 不在场）允许内联数字，且须标注"摘录自本表，变更需同 commit 同步"。
>
| 指标 | 达标值 | 最低值 | 适用 |
|------|-------:|-------:|------|
| 行覆盖率 | 80% | 60% | 全部项目 |
| 分支覆盖率 | 80% | 60% | 全部项目 |
| 变异得分 | 80% | 60% | 启用变异测试的项目；核心业务逻辑按达标值要求 |
| 每测试具体断言数 | ≥ 1 | — | 弱断言（`toBeDefined`/`toBeTruthy`/`not.toBeNull`）作为唯一断言 → [Blocker] |

### 单元测试约束

- [ ] **每个测试的具体断言数符合[核心阈值表](#核心阈值表)**
- [ ] **禁止弱断言作为唯一断言** (`toBeDefined`, `toBeTruthy`, `not.toBeNull`)
- [ ] **测试名称必须描述预期行为**——`test('works')` 这类名字在失败时不提供任何诊断信息
- [ ] **一个测试只验证一个行为**——多个断言塞一个测试，失败时定位不到是哪条 AC 挂了
- [ ] **测试依据来自需求，不是代码**
- [ ] **不按文本读源码断言代码结构**（如读源文件匹配方法名、行号、文件布局）——每次拆分、搬移都要跟着改测试；结构要求用编译器 / AST 工具或体量门检查
- [ ] 只 Mock 外部依赖，不 Mock 内部实现

> 详细指南见 [testing/unit.md](testing/unit.md)

### 覆盖率约束

- [ ] **行/分支覆盖率达标**（阈值与分级见[核心阈值表](#核心阈值表)）

### 变异测试约束（推荐）

- [ ] 变异得分达标（阈值见[核心阈值表](#核心阈值表)；核心业务逻辑按达标值要求）

> 配置见 [testing/mutation.md](testing/mutation.md)

### 集成测试约束

- [ ] 必须验证模块间数据流
- [ ] 必须验证接口契约
- [ ] 测试数据必须独立

> 详细指南见 [testing/integration.md](testing/integration.md)

### E2E 测试约束

- [ ] **P0 场景必须 100% 覆盖**
- [ ] 使用显式等待，禁止硬编码延时

> 详细指南见 [testing/e2e.md](testing/e2e.md)

### 需求追溯约束

- [ ] keel 项目里每条行为型 AC 必须有对应测试，缺没缺看 `keel trace`，写法见 verify [用例设计](../../verify/references/case-design.md#写入)

---

## 代码分支覆盖分析

> 找出需求没写到、但出错会让系统崩的路径（参数校验、空值、异常处理、循环边界、隐式 else），补上测试。是对 AC 测试的补充，不是替代。覆盖率工具显示分支不足、变异测试有存活变异体时也用它。

### 分支覆盖分析约束

- [ ] **先写需求驱动测试，再补分支**；keel 任务的补充测试只在 Commit T 之前加，之后才发现要补的，另开一张卡
- [ ] **业务逻辑分支应回溯为 AC 对应的正式测试**

> 详细分析流程和示例见 [testing/branch-coverage.md](testing/branch-coverage.md)

---

## Quick Reference

### 测试命名

沿用项目既有测试命名惯例；没有惯例时可参考：

```
[被测方法] 应该 [预期行为] 当 [条件]
```

### 测试结构 (AAA)

```
Arrange → Act → Assert (具体断言)
```

### 禁止的弱断言

```javascript
// ❌ 禁止
expect(result).toBeDefined();
expect(result).toBeTruthy();
expect(result).not.toBeNull();

// ✅ 要求
expect(result.status).toBe('success');
expect(result.items).toHaveLength(3);
```

### 常用命令

```bash
# 覆盖率
npm test -- --coverage          # Jest
pytest --cov=src               # pytest
go test -cover ./...           # Go

# 变异测试
npx stryker run                # JS/TS
mutmut run                     # Python
mvn pitest:mutationCoverage    # Java
```

## 分类型指南

| 文件 | 内容 |
|------|------|
| [testing/unit.md](testing/unit.md) | 单元测试写法 |
| [testing/integration.md](testing/integration.md) | 集成测试策略与示例 |
| [testing/e2e.md](testing/e2e.md) | E2E 测试写法 |
| [testing/branch-coverage.md](testing/branch-coverage.md) | 代码分支覆盖分析流程与示例 |
| [testing/mutation.md](testing/mutation.md) | 各语言变异测试安装、运行与最小配置 |
