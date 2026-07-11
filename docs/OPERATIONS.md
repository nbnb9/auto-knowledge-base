# Operations

本文档说明如何日常运行、排查和维护 Auto Knowledge Base。

## 初始化

```powershell
python .\kb.py init
```

初始化会创建：

- `inbox/`
- `vault/`
- `state/`
- `archive/`
- `logs/`

## 手动导入

```powershell
python .\kb.py ingest
```

导入后检查状态：

```powershell
python .\kb.py status
```

## 强制重跑

默认相同文件会跳过。需要重新处理时：

```powershell
python .\kb.py ingest --force
```

注意：强制重跑会生成新的笔记文件，不会覆盖旧笔记。

## 重建索引

```powershell
python .\kb.py reindex
```

当 `state/index.json` 损坏或需要根据 manifest 重建时使用。

## 前台监听

```powershell
python .\kb.py watch --interval 60
```

适合测试。生产使用更推荐系统计划任务。

## Windows 计划任务

```powershell
.\install-windows-task.ps1 -EveryMinutes 30
```

查看任务：

```powershell
Get-ScheduledTask -TaskName "AutoKnowledgeBase-Ingest"
```

删除任务：

```powershell
Unregister-ScheduledTask -TaskName "AutoKnowledgeBase-Ingest" -Confirm:$false
```

## 日志

日志在：

```text
logs/YYYY-MM-DD.log
```

日志记录成功导入和错误信息，不应提交到 Git。

## 常见问题

### 中文输出乱码

优先使用 `run.ps1`，它会设置 UTF-8 输出：

```powershell
.\run.ps1 search "知识库"
```

### PDF 无法导入

安装可选依赖：

```powershell
python -m pip install pypdf
```

### 文件重复导入

系统基于文件哈希防重复。如果你修改了文件内容，哈希会变化，会被视为新资料。

### Obsidian 看不到笔记

确认 Obsidian 打开的是项目里的 `vault/`，不是项目根目录。

### 搜索不到新内容

先运行：

```powershell
python .\kb.py ingest
```

如果仍异常，重建索引：

```powershell
python .\kb.py reindex
```
