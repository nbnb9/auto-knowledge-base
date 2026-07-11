# Configuration

配置文件是 `config.json`。

## paths

```json
{
  "paths": {
    "inbox": "inbox",
    "vault": "vault",
    "state": "state",
    "archive": "archive",
    "logs": "logs"
  }
}
```

路径都是相对项目根目录的相对路径。

## vault_dirs

```json
{
  "vault_dirs": [
    "00_Inbox",
    "01_Literature",
    "02_Notes",
    "03_Concepts",
    "04_Projects",
    "05_Resources",
    "99_Archive"
  ]
}
```

`init` 会自动创建这些目录。

## processing

```json
{
  "processing": {
    "min_text_chars": 20,
    "max_summary_sentences": 5,
    "max_summary_chars": 900,
    "keyword_count": 8,
    "store_full_text_in_index": true
  }
}
```

字段说明：

- `min_text_chars`：低于这个长度的文件不导入
- `max_summary_sentences`：摘要最多句数
- `max_summary_chars`：摘要最大字符数
- `keyword_count`：标签数量
- `store_full_text_in_index`：是否把全文写入搜索索引

如果你的资料敏感，且不希望全文进入 `state/index.json`，可以设为 `false`。系统仍会保存前 1200 个字符用于搜索。

## routing

默认：

```json
{
  "routing": {
    "mode": "inbox_first",
    "default_dir": "00_Inbox"
  }
}
```

可选模式：

- `inbox_first`：全部进入 `00_Inbox`
- `auto`：根据规则自动分类

开启自动分类：

```json
{
  "routing": {
    "mode": "auto",
    "default_dir": "00_Inbox",
    "rules": [
      {
        "target": "04_Projects",
        "terms": ["项目", "计划", "需求", "roadmap"]
      }
    ]
  }
}
```

自动分类是按规则顺序匹配，命中第一个规则后停止。

## source_archive

```json
{
  "source_archive": {
    "enabled": true,
    "dir": "archive/sources"
  }
}
```

开启后，导入时会把原始文件复制到归档目录。系统不会删除 `inbox/` 原文件。

如果不需要备份：

```json
{
  "source_archive": {
    "enabled": false
  }
}
```
