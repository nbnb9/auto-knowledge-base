# Architecture

Auto Knowledge Base 的核心目标是把资料处理流程拆成可验证、可替换的阶段。

## 设计目标

- 资料先安全入库，再做智能增强
- 每一步都有本地文件作为结果，便于检查和回滚
- 默认不依赖外部服务
- 支持 Obsidian 的普通 Markdown 工作流
- 对重复文件有明确处理策略

## 数据流

```text
Source files / URLs
  -> inbox/
  -> text extraction
  -> text normalization
  -> metadata extraction
  -> summarization
  -> keyword extraction
  -> Markdown rendering
  -> vault/
  -> manifest + index
```

## 主要模块

### 输入层

入口是 `inbox/` 和 `add-url`。

本地文件由 `iter_inbox_files()` 扫描。网页由 `fetch_url()` 抓取并保存为 Markdown 源文件，再走同一条导入流程。

### 文本提取层

`read_source_text()` 根据扩展名选择读取方式：

- 文本类文件直接读取
- HTML 先去除标签
- RTF 做轻量清洗
- DOCX 从 `word/document.xml` 提取文本
- PDF 需要可选依赖 `pypdf`

### 处理层

处理层包含：

- `extract_title()`
- `summarize()`
- `extract_keywords()`
- `route_note()`
- `make_note()`

当前摘要和标签使用本地规则，避免第一版引入 API 依赖。

### 入库层

生成 Markdown 后写入 `vault/<target_dir>/`。默认目标目录是 `00_Inbox`。

笔记文件名包含时间戳，降低重名冲突概率。

### 状态层

`state/manifest.json` 保存已处理文件记录：

- 原始文件路径
- 生成笔记路径
- 文件哈希
- 内容哈希
- 标签
- 摘要

`state/index.json` 是搜索索引。当前是 JSON 文件，后续可替换为 SQLite 或向量数据库。

## 防重复策略

防重复基于原始文件 SHA-256。相同文件再次进入 `inbox/` 时，默认跳过。

强制重跑：

```powershell
python .\kb.py ingest --force
```

## 为什么默认进入 00_Inbox

自动分类一开始容易引入错误。知识库系统的第一优先级是：

1. 不丢资料
2. 不误删原文
3. 不重复生成大量垃圾笔记
4. 让用户能人工复核

因此默认 `routing.mode = inbox_first`。当标签和分类规则稳定后，再切换到 `auto`。

## 可替换点

后续可以替换或增强：

- 摘要器：本地规则 -> LLM
- 标签器：词频规则 -> LLM/NER
- 索引：JSON -> SQLite/SQLite FTS
- 检索：关键词 -> 向量检索/RAG
- 调度：Windows Task Scheduler -> Cron/Docker/GitHub Actions
