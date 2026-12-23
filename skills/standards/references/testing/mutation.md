# 变异测试配置

各语言变异测试工具的安装、运行命令与最小配置。通过 / 失败阈值一律按 [核心阈值表](../testing.md#核心阈值表) 填，配置示例不写数字。

| 语言 | 工具 |
|------|------|
| JavaScript/TypeScript | Stryker |
| Python | mutmut |
| Java | PIT |
| C# (.NET) | Stryker.NET |
| C/C++ | Mull |
| Swift | Muter |
| Go | go-mutesting |
| Rust | cargo-mutants |

---

## JavaScript/TypeScript (Stryker)

```bash
npm install --save-dev @stryker-mutator/core @stryker-mutator/jest-runner   # Vitest 用 @stryker-mutator/vitest-runner
npx stryker run                                    # 完整运行
npx stryker run --mutate "src/services/**/*.ts"    # 只对指定文件
npx stryker run --incremental                      # 增量模式
```

```javascript
// stryker.conf.js
module.exports = {
  mutate: ['src/**/*.ts', '!src/**/*.test.ts', '!src/**/*.d.ts'],
  testRunner: 'jest',            // jest | vitest | mocha | karma
  reporters: ['html', 'clear-text', 'progress'],
  coverageAnalysis: 'perTest',
  thresholds: { /* high / low / break：按核心阈值表填 */ },
  incremental: true,
};
```

## Python (mutmut)

```bash
pip install mutmut
mutmut run                                   # 运行
mutmut results                               # 结果摘要
mutmut show <id>                             # 查看存活变异体
mutmut run --paths-to-mutate=src/services/   # 只对指定目录
```

```toml
# pyproject.toml
[tool.mutmut]
paths_to_mutate = "src/"
tests_dir = "tests/"
runner = "pytest"
```

## Java (PIT)

```bash
mvn org.pitest:pitest-maven:mutationCoverage   # Maven
./gradlew pitest                               # Gradle（插件 info.solidsoft.pitest）
```

```xml
<!-- pom.xml：pitest-maven 插件，JUnit 5 另加依赖 pitest-junit5-plugin -->
<configuration>
    <targetClasses><param>com.example.service.*</param></targetClasses>
    <targetTests><param>com.example.*Test</param></targetTests>
    <!-- mutationThreshold / coverageThreshold：按核心阈值表填 -->
    <outputFormats><outputFormat>HTML</outputFormat></outputFormats>
    <excludedClasses><param>*Config</param></excludedClasses>
</configuration>
```

## C# / .NET (Stryker.NET)

```bash
dotnet tool install dotnet-stryker
cd YourProject.Tests && dotnet stryker -c stryker-config.json
```

```json
{
  "stryker-config": {
    "project": "YourProject.csproj",
    "mutate": ["**/*.cs", "!**/Program.cs"],
    "reporters": ["html", "progress"],
    "thresholds": {}
  }
}
```

`thresholds` 的 `high` / `low` / `break` 按核心阈值表填。

## C/C++ (Mull)

```bash
brew install mull-project/mull/mull-runner   # 或 apt-get install mull
cmake -DCMAKE_C_FLAGS="-fembed-bitcode -g -O0" -DCMAKE_CXX_FLAGS="-fembed-bitcode -g -O0" ..
make && mull-runner --report-dir=./mull-report ./your_test_binary
```

```yaml
# mull.yml
mutators: [cxx_add_to_sub, cxx_lt_to_le, cxx_eq_to_ne, cxx_and_to_or, negate_mutator, remove_void_call]
excludePaths: [".*test.*", ".*third_party.*"]
```

须用 Clang 编译（GCC 不支持 `-fembed-bitcode`），带 `-g -O0`；大项目只对核心模块运行。

## Swift (Muter)

```bash
brew install muter-mutation-testing/muter/muter
muter init   # 首次生成配置
muter run
```

```yaml
# muter.conf.yml
xcodeproj: YourProject.xcodeproj
exclude: ["**/*Tests*", "**/*Mock*"]
```

仅能在 macOS 上运行（需要 xcodebuild）。

## Go (go-mutesting)

```bash
go install github.com/zimmski/go-mutesting/cmd/go-mutesting@latest
go-mutesting ./pkg/service/...                 # 对指定包
go-mutesting --blacklist "_test.go" ./...      # 排除测试文件
go-mutesting --exec "go test -v" ./...         # 自定义测试命令
```

工具成熟度较低，建议只对核心模块运行。

## Rust (cargo-mutants)

```bash
cargo install cargo-mutants
cargo mutants                    # 运行
cargo mutants --file src/lib.rs  # 只对指定文件
```

```toml
# .cargo/mutants.toml
exclude_globs = ["**/tests/**", "**/benches/**"]
exclude_re = ["^test_"]
```

---

## 分数解读

判定口径见 [核心阈值表](../testing.md#核心阈值表)；存活变异体比分数更有信息量，逐个看它们暴露了哪些断言缺口。

## 常见问题

**太慢**：用增量模式、排除配置类等非核心代码、只在 PR 时运行、分模块拆成多个 CI 任务。

**排除不合理的变异**：

```javascript
// Stryker disable next-line all
const DEBUG = true;
```

```java
@Generated  // PIT 自动跳过
public class Config {}
```

```python
x = 1  # pragma: no mutate
```
