import argparse
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
KB_PATH = PROJECT_ROOT / "kb.py"
SPEC = importlib.util.spec_from_file_location("kb", KB_PATH)
kb = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(kb)


def run_quietly(callback, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return callback(*args)


def test_config():
    return {
        "paths": {
            "inbox": "inbox",
            "vault": "vault",
            "state": "state",
            "archive": "archive",
            "logs": "logs",
        },
        "vault_dirs": [
            "00_Inbox",
            "01_Literature",
            "02_Notes",
            "03_Concepts",
            "04_Projects",
            "05_Resources",
            "99_Archive",
        ],
        "processing": {
            "min_text_chars": 20,
            "max_summary_sentences": 3,
            "max_summary_chars": 500,
            "keyword_count": 6,
            "store_full_text_in_index": True,
        },
        "routing": {
            "mode": "inbox_first",
            "default_dir": "00_Inbox",
            "rules": [
                {
                    "target": "04_Projects",
                    "terms": ["项目", "project"],
                }
            ],
        },
        "source_archive": {
            "enabled": True,
            "dir": "archive/sources",
        },
    }


class KnowledgeBaseTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.original_root = kb.ROOT
        self.original_config_file = kb.CONFIG_FILE
        self.original_manifest_file = kb.MANIFEST_FILE
        self.original_index_file = kb.INDEX_FILE

        kb.ROOT = self.root
        kb.CONFIG_FILE = self.root / "config.json"
        kb.MANIFEST_FILE = self.root / "state" / "manifest.json"
        kb.INDEX_FILE = self.root / "state" / "index.json"
        kb.CONFIG_FILE.write_text(json.dumps(test_config(), ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        kb.ROOT = self.original_root
        kb.CONFIG_FILE = self.original_config_file
        kb.MANIFEST_FILE = self.original_manifest_file
        kb.INDEX_FILE = self.original_index_file
        self.temp_dir.cleanup()

    def test_ingest_creates_obsidian_note_and_index(self):
        self.assertEqual(run_quietly(kb.cmd_init, argparse.Namespace()), 0)
        source = self.root / "inbox" / "sample.md"
        source.write_text(
            "# Codex + Obsidian 自动化知识库\n\n"
            "这个项目把资料放入 inbox，然后自动生成带 YAML 元数据的 Markdown 笔记。"
            "系统会提取摘要、标签，并建立本地搜索索引。",
            encoding="utf-8",
        )

        self.assertEqual(run_quietly(kb.cmd_ingest, argparse.Namespace(force=False)), 0)

        notes = list((self.root / "vault" / "00_Inbox").glob("*.md"))
        self.assertEqual(len(notes), 1)
        note_text = notes[0].read_text(encoding="utf-8")
        self.assertIn("title:", note_text)
        self.assertIn("## 摘要", note_text)
        self.assertIn("## 标签", note_text)

        index = json.loads((self.root / "state" / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["count"], 1)
        self.assertEqual(len(index["records"]), 1)

    def test_duplicate_file_is_skipped(self):
        run_quietly(kb.cmd_init, argparse.Namespace())
        source = self.root / "inbox" / "sample.md"
        source.write_text(
            "# 自动化知识库\n\n"
            "重复导入时，系统应该基于文件哈希跳过已经处理过的资料，避免生成重复笔记。",
            encoding="utf-8",
        )

        self.assertEqual(run_quietly(kb.cmd_ingest, argparse.Namespace(force=False)), 0)
        self.assertEqual(run_quietly(kb.cmd_ingest, argparse.Namespace(force=False)), 0)

        notes = list((self.root / "vault" / "00_Inbox").glob("*.md"))
        self.assertEqual(len(notes), 1)

    def test_search_returns_matching_record(self):
        run_quietly(kb.cmd_init, argparse.Namespace())
        source = self.root / "inbox" / "search.md"
        source.write_text(
            "# RAG 知识库检索\n\n"
            "向量数据库和本地索引可以帮助知识库进行检索。当前版本先使用关键词搜索。",
            encoding="utf-8",
        )
        run_quietly(kb.cmd_ingest, argparse.Namespace(force=False))

        results = kb.search_records("知识库 检索", limit=3)

        self.assertEqual(len(results), 1)
        self.assertIn("RAG", results[0][1]["title"])

    def test_strip_html_removes_scripts_and_tags(self):
        text = kb.strip_html("<html><script>bad()</script><body><h1>标题</h1><p>正文内容</p></body></html>")

        self.assertIn("标题", text)
        self.assertIn("正文内容", text)
        self.assertNotIn("bad()", text)
        self.assertNotIn("<h1>", text)


if __name__ == "__main__":
    unittest.main()
