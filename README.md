# Auto Knowledge Base

本项目是一个本地优先的全自动化知识库系统。它把零散资料自动转换成适合 Obsidian 使用的结构化 Markdown 笔记，并生成本地检索索引。

当前版本定位是稳定 MVP：先把“资料进入系统、自动清洗、自动入库、可检索”这条主线跑通。LLM 摘要、向量数据库、RAG、多智能体调度属于后续增强，不在第一版里强行引入。

## Demo

![Auto Knowledge Base workflow overview](docs/assets/workflow-overview.png)

![Terminal ingest and search demo](docs/assets/terminal-ingest.png)

![Generated Obsidian note preview](docs/assets/generated-note.png)

## 核心能力

- 本地文件导入：支持 Markdown、TXT、HTML、CSV、JSON、YAML、RTF、DOCX
- 网页导入：通过 URL 抓取网页正文并写入知识库
- 自动处理：提取标题、清洗文本、生成摘要、提取标签
- Obsidian 入库：生成带 YAML front matter 的 Markdown 笔记
- 防重复：基于 SHA-256 文件哈希跳过重复资料
- 本地搜索：生成 `state/index.json`，支持关键词搜索和相关片段查询
- 自动运行：支持前台 watch 模式和 Windows 计划任务
- 本地优先：默认不依赖云服务、不需要 API Key

## 系统架构

```text
inbox 原始资料
  -> kb.py ingest
  -> 读取文本
  -> 清洗格式
  -> 提取标题
  -> 生成摘要
  -> 提取标签
  -> 写入 vault/00_Inbox/*.md
  -> 复制原始文件到 archive/sources/
  -> 写入 state/manifest.json 防重复
  -> 写入 state/index.json 支持搜索
```

默认策略是 `inbox_first`：所有新资料先进入 `vault/00_Inbox/`。这是有意设计。稳定的知识库系统应该先保证不误分、不丢资料，再逐步开启自动分类。

## 目录结构

```text
auto_knowledge_base/
  kb.py                         # 主程序
  config.json                   # 默认配置
  run.ps1                       # Windows PowerShell 入口
  install-windows-task.ps1      # Windows 计划任务安装脚本
  inbox/                        # 原始资料入口
  vault/                        # Obsidian vault
    00_Inbox/
    01_Literature/
    02_Notes/
    03_Concepts/
    04_Projects/
    05_Resources/
    99_Archive/
  state/                        # 运行状态和索引，默认不提交
  archive/                      # 原始文件备份，默认不提交
  logs/                         # 运行日志，默认不提交
  docs/                         # 详细文档
  examples/                     # 示例资料和示例输出
  tests/                        # 基础测试
```

## 环境要求

- Python 3.10 或更高版本
- Windows PowerShell 可选，仅用于 `run.ps1` 和计划任务脚本
- Obsidian 可选，用于打开生成的 `vault/`

默认没有第三方依赖。PDF 支持是可选能力，需要单独安装：

```powershell
python -m pip install pypdf
```

## 快速开始

```powershell
git clone https://github.com/<your-name>/auto-knowledge-base.git
cd auto-knowledge-base

python .\kb.py init
python .\kb.py status
```

Windows 用户也可以使用封装脚本：

```powershell
.\run.ps1 init
.\run.ps1 status
```

## 导入本地文件

把资料复制到 `inbox/`：

```text
inbox/
  article.md
  report.docx
  notes.txt
```

执行导入：

```powershell
.\run.ps1 ingest
```

生成的笔记会出现在：

```text
vault/00_Inbox/
```

每篇笔记包含：

- YAML 元数据
- 自动摘要
- 自动标签
- 原始正文

示例结构：

```yaml
---
title: "Codex + Obsidian 自动化知识库方案"
created: "2026-07-11T14:44:31+08:00"
source: "inbox/example-codex-obsidian.md"
source_type: "md"
content_hash: "..."
status: "processed"
tags:
  - "知识库"
  - "自动化"
---
```

## 导入网页

```powershell
.\run.ps1 add-url "https://example.com/article"
```

系统会把网页保存到 `inbox/web/`，然后生成 Obsidian 笔记。

## 搜索知识库

```powershell
.\run.ps1 search "Codex Obsidian"
```

返回匹配笔记、路径、标签和摘要。

## 查询相关片段

```powershell
.\run.ps1 ask "怎么搭建自动化知识库"
```

当前 `ask` 是检索式问答：只返回相关原文片段，不生成编造性回答。后续接入 LLM 后，可以升级成生成式问答。

## 自动运行

前台持续监听：

```powershell
.\run.ps1 watch --interval 60
```

每 60 秒扫描一次 `inbox/`。

安装 Windows 计划任务：

```powershell
.\install-windows-task.ps1 -EveryMinutes 30
```

之后系统每 30 分钟自动执行一次导入。

## 和 Obsidian 配合

1. 打开 Obsidian
2. 选择 `Open folder as vault`
3. 选择本项目里的 `vault/`
4. 新资料会先进入 `00_Inbox/`
5. 人工整理成熟后，再移动到 `01_Literature`、`03_Concepts`、`04_Projects` 等目录

推荐先安装 Obsidian 插件：

- Dataview：基于 YAML 元数据创建视图
- Omnisearch：增强全文搜索
- Calendar：按日期组织笔记时有用

## 配置

主要配置在 [config.json](config.json)。

关键项：

- `paths.inbox`：原始资料入口
- `paths.vault`：Obsidian 知识库目录
- `processing.keyword_count`：自动标签数量
- `routing.mode`：路由模式，默认 `inbox_first`
- `source_archive.enabled`：是否备份原始文件

开启自动分类：

```json
{
  "routing": {
    "mode": "auto"
  }
}
```

详细配置说明见 [docs/CONFIGURATION.md](docs/CONFIGURATION.md)。

## 命令参考

```powershell
python .\kb.py init
python .\kb.py status
python .\kb.py ingest
python .\kb.py ingest --force
python .\kb.py add-url "https://example.com"
python .\kb.py search "关键词"
python .\kb.py ask "问题"
python .\kb.py reindex
python .\kb.py watch --interval 60
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 发布状态

当前版本：`0.1.0`

适合：

- 个人知识库
- 小团队资料整理
- Obsidian 自动入库
- 本地优先的资料沉淀

暂不适合：

- 多人实时协同编辑
- 企业级权限系统
- 高精度语义搜索
- 需要强一致性的文档管理系统

## 路线图

见 [docs/ROADMAP.md](docs/ROADMAP.md)。

## 贡献

欢迎提交 issue 和 pull request。贡献前请阅读：

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [SECURITY.md](SECURITY.md)

## 许可证

MIT License。见 [LICENSE](LICENSE)。
