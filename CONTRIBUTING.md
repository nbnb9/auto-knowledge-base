# Contributing

感谢你考虑贡献 Auto Knowledge Base。这个项目优先保持简单、可靠、可审计。

## 开发原则

- 本地优先：默认不把用户资料发送到外部服务
- 可维护优先：先保证稳定入库，再增加智能能力
- 标准库优先：新增依赖必须有明确收益
- 数据安全优先：不要把 `inbox/`、`vault/`、`archive/`、`state/`、`logs/` 中的真实用户数据提交到仓库

## 本地开发

```powershell
git clone https://github.com/<your-name>/auto-knowledge-base.git
cd auto-knowledge-base
python .\kb.py init
python -m unittest discover -s tests
```

## 提交流程

1. Fork 仓库
2. 创建功能分支
3. 修改代码和文档
4. 运行测试
5. 提交 pull request

建议分支命名：

```text
feature/docx-improvements
fix/windows-path-handling
docs/configuration-guide
```

## Pull Request 要求

PR 应包含：

- 变更目的
- 主要实现方式
- 测试结果
- 对现有行为的影响
- 是否引入新依赖

涉及数据处理、文件写入、自动删除、网络请求的变更，需要说明安全边界。

## 代码风格

- Python 代码保持清晰直接
- 优先使用标准库
- 不引入隐藏网络请求
- 不自动删除用户原始资料
- 错误信息应明确指出哪个文件或命令失败

## 测试

运行：

```powershell
python -m unittest discover -s tests
```

新增功能应至少覆盖：

- 正常路径
- 重复导入
- 空内容或异常输入
- 不同操作系统路径行为，必要时

## 文档

用户可见行为发生变化时，需要同步更新：

- `README.md`
- `docs/CONFIGURATION.md`
- `docs/OPERATIONS.md`
- `CHANGELOG.md`

## 不接受的贡献

- 默认上传用户资料到第三方服务
- 自动删除用户原始文件
- 大规模重构但没有明确收益
- 新增重依赖但没有替代方案说明
- 只适配单一私有工作流的硬编码逻辑
