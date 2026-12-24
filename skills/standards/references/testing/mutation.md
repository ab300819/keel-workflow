# 变异测试配置

通过 / 失败阈值按[核心阈值表](../testing.md#核心阈值表)填进工具配置（Stryker 的 `thresholds`、PIT 的 `mutationThreshold`）。配置写法以工具官方文档为准。

| 语言 | 工具 | 运行 | 注意 |
|------|------|------|------|
| JavaScript / TypeScript | Stryker | `npx stryker run --incremental`，`--mutate "src/services/**/*.ts"` 限定范围 | 按测试框架装对应 runner |
| Python | mutmut | `mutmut run`，`mutmut results`，`mutmut show <id>` | 范围写在 `[tool.mutmut]` |
| Java | PIT | `mvn org.pitest:pitest-maven:mutationCoverage`，`./gradlew pitest` | JUnit 5 另加 `pitest-junit5-plugin` |
| C# (.NET) | Stryker.NET | `dotnet stryker` | 在测试项目目录里跑 |
| C / C++ | Mull | `mull-runner <测试程序>` | 须用 Clang，带 `-g -O0` |
| Swift | Muter | `muter init`，`muter run` | 只能在 macOS 上跑 |
| Go | go-mutesting | `go-mutesting ./pkg/service/...` | 工具成熟度低，只对核心模块跑 |
| Rust | cargo-mutants | `cargo mutants --file src/lib.rs` | — |

**怎么看结果**：存活的变异体比分数更有信息量，逐个看它暴露了哪条断言缺口。

**太慢**：用增量模式、排除配置类等非核心代码、只对本次改动的模块跑。

**不合理的变异**：用工具自带的排除标记（`// Stryker disable next-line all`、`# pragma: no mutate`），并写明原因。
