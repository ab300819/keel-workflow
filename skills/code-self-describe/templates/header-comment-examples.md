# 源文件头部注释示例

三行，放在文件最开始、import 之前；shebang、编码声明、许可证等必须在首行的留在它前面。注释符号按语言换（`//`、`#`）。

| 字段 | 写什么 |
|------|--------|
| INPUT | 依赖哪些模块或服务，括号里写用途；没有就写「无外部依赖」 |
| OUTPUT | 公开的函数、类、接口，括号里写做什么 |
| POS | 在系统里的位置和角色 |

```typescript
// INPUT: UserRepository (数据访问), ValidatorService (输入校验)
// OUTPUT: createUser(), getUser() (用户增查)
// POS: 用户模块核心服务层，处理用户业务逻辑

import { UserRepository } from './user.repository';
```

```python
#!/usr/bin/env python3
# INPUT: 环境变量 (DATABASE_URL, JWT_SECRET)
# OUTPUT: load_config() (读取并校验应用配置)
# POS: 全局配置层
```
