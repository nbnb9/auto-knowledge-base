#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
import urllib.request
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


ROOT = Path(__file__).resolve().parent
CONFIG_FILE = ROOT / "config.json"
MANIFEST_FILE = ROOT / "state" / "manifest.json"
INDEX_FILE = ROOT / "state" / "index.json"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".tsv",
    ".json",
    ".yaml",
    ".yml",
    ".html",
    ".htm",
    ".log",
    ".rtf",
}

KNOWN_TERMS = [
    "Codex",
    "Obsidian",
    "知识库",
    "自动化",
    "信息源",
    "采集",
    "清洗",
    "摘要",
    "标签",
    "索引",
    "检索",
    "语义检索",
    "向量",
    "RAG",
    "Prompt",
    "YAML",
    "Markdown",
    "Dataview",
    "项目",
    "任务",
    "笔记",
    "文档",
    "系统",
    "工作流",
    "API",
    "OpenAI",
    "Claude",
]

STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "this",
    "that",
    "into",
    "your",
    "you",
    "are",
    "was",
    "were",
    "will",
    "can",
    "not",
    "but",
    "或者",
    "以及",
    "通过",
    "进行",
    "一个",
    "一种",
    "这个",
    "这些",
    "我们",
    "可以",
    "需要",
    "用于",
    "如果",
    "因为",
    "所以",
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_config() -> Dict[str, Any]:
    if not CONFIG_FILE.exists():
        raise SystemExit(f"Missing config: {CONFIG_FILE}")
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def path_from_config(config: Dict[str, Any], key: str) -> Path:
    return ROOT / config["paths"][key]


def ensure_dirs(config: Dict[str, Any]) -> None:
    for key in ["inbox", "vault", "state", "archive", "logs"]:
        path_from_config(config, key).mkdir(parents=True, exist_ok=True)
    vault = path_from_config(config, "vault")
    for name in config["vault_dirs"]:
        (vault / name).mkdir(parents=True, exist_ok=True)
    source_archive = ROOT / config["source_archive"]["dir"]
    source_archive.mkdir(parents=True, exist_ok=True)


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def load_json(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        backup = path.with_suffix(path.suffix + ".broken")
        path.replace(backup)
        return default


def save_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def log_event(config: Dict[str, Any], message: str) -> None:
    log_dir = path_from_config(config, "logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.log"
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(f"{now_iso()} {message}\n")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def content_hash(text: str) -> str:
    normalized = re.sub(r"\s+", " ", text.strip())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def read_plain_text(path: Path) -> str:
    for encoding in ["utf-8-sig", "utf-8", "gb18030", "cp1252"]:
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_bytes().decode("utf-8", errors="ignore")


def strip_html(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<br\s*/?>", "\n", raw)
    raw = re.sub(r"(?s)</p\s*>", "\n", raw)
    raw = re.sub(r"(?s)<.*?>", " ", raw)
    raw = html.unescape(raw)
    return normalize_text(raw)


def extract_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")
    xml = re.sub(r"</w:p>", "\n", xml)
    parts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", xml)
    return normalize_text(html.unescape("".join(parts)))


def extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        try:
            from PyPDF2 import PdfReader  # type: ignore
        except ImportError as exc:
            raise RuntimeError("PDF support needs pypdf: python -m pip install pypdf") from exc
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return normalize_text("\n".join(pages))


def read_source_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in [".html", ".htm"]:
        return strip_html(read_plain_text(path))
    if ext == ".rtf":
        text = read_plain_text(path)
        text = re.sub(r"\\[a-zA-Z]+\d* ?", " ", text)
        text = re.sub(r"[{}]", " ", text)
        return normalize_text(text)
    if ext == ".docx":
        return extract_docx(path)
    if ext == ".pdf":
        return extract_pdf(path)
    if ext in TEXT_EXTENSIONS:
        return normalize_text(read_plain_text(path))
    return normalize_text(read_plain_text(path))


def normalize_text(text: str) -> str:
    text = text.replace("\ufeff", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_title(path: Path, text: str, fallback: Optional[str] = None) -> str:
    for line in text.splitlines()[:50]:
        match = re.match(r"^\s{0,3}#\s+(.+?)\s*$", line)
        if match:
            return clean_title(match.group(1))
    for line in text.splitlines()[:30]:
        line = line.strip()
        if 4 <= len(line) <= 80 and not line.startswith(("---", "-", "*", ">")):
            return clean_title(line)
    return clean_title(fallback or path.stem)


def clean_title(title: str) -> str:
    title = re.sub(r"\s+", " ", title).strip()
    title = title.strip("#*`[]() ")
    return title[:120] or "Untitled"


def split_sentences(text: str) -> List[str]:
    compact = re.sub(r"\s+", " ", text)
    chunks = re.split(r"(?<=[。！？!?\.])\s+|[\n\r]+", compact)
    sentences = []
    for chunk in chunks:
        chunk = chunk.strip(" -\t")
        if len(chunk) >= 12:
            sentences.append(chunk)
    return sentences


def tokenize(text: str) -> List[str]:
    tokens: List[str] = []
    lower = text.lower()

    for term in KNOWN_TERMS:
        count = len(re.findall(re.escape(term.lower()), lower, flags=re.IGNORECASE))
        tokens.extend([term] * count)

    for word in re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", text):
        key = word.lower()
        if key not in STOPWORDS and len(key) <= 32:
            tokens.append(key)

    chinese_runs = re.findall(r"[\u4e00-\u9fff]{2,}", text)
    for run in chinese_runs:
        if len(run) <= 6 and run not in STOPWORDS:
            tokens.append(run)
        else:
            for size in [4, 3, 2]:
                for i in range(0, max(0, len(run) - size + 1), size):
                    part = run[i : i + size]
                    if len(part) == size and part not in STOPWORDS:
                        tokens.append(part)
    return tokens


def extract_keywords(text: str, title: str, limit: int) -> List[str]:
    title_tokens = set(tokenize(title))
    counts = Counter(tokenize(text))
    scored: List[Tuple[float, str]] = []
    for token, count in counts.items():
        if token.lower() in STOPWORDS or len(token) < 2:
            continue
        score = float(count)
        if token in title_tokens:
            score *= 1.8
        if token in KNOWN_TERMS:
            score *= 1.5
        scored.append((score, token))
    scored.sort(key=lambda item: (-item[0], item[1]))
    result = []
    seen = set()
    for _, token in scored:
        tag = clean_tag(token)
        if tag and tag not in seen:
            seen.add(tag)
            result.append(tag)
        if len(result) >= limit:
            break
    return result


def summarize(text: str, keywords: List[str], max_sentences: int, max_chars: int) -> str:
    summary_source = re.sub(r"(?m)^\s{0,3}#{1,6}\s+.+$", "", text)
    summary_source = re.sub(r"(?s)^---\n.*?\n---\n", "", summary_source).strip()
    sentences = split_sentences(summary_source or text)
    if not sentences:
        return text[:max_chars].strip()

    keyword_set = {k.lower() for k in keywords}
    scored: List[Tuple[float, int, str]] = []
    for idx, sentence in enumerate(sentences[:80]):
        sentence_lower = sentence.lower()
        score = 0.0
        for keyword in keyword_set:
            if keyword and keyword.lower() in sentence_lower:
                score += 2.0
        score += max(0.0, 1.5 - idx * 0.04)
        if len(sentence) > 240:
            score -= 0.5
        scored.append((score, idx, sentence))

    selected = sorted(scored, key=lambda item: (-item[0], item[1]))[:max_sentences]
    selected.sort(key=lambda item: item[1])
    summary = " ".join(item[2] for item in selected)
    if len(summary) > max_chars:
        summary = summary[: max_chars - 1].rstrip() + "..."
    return summary


def clean_tag(tag: str) -> str:
    tag = tag.strip().strip("#").replace(" ", "-")
    tag = re.sub(r"[\\/:*?\"<>|,.;，。；：！？!?\[\]{}()（）]+", "", tag)
    tag = tag.strip("-_")
    if len(tag) > 30:
        tag = tag[:30]
    return tag


def slugify(title: str) -> str:
    slug = re.sub(r"[\\/:*?\"<>|]+", "", title)
    slug = re.sub(r"\s+", "-", slug).strip("-_. ")
    slug = slug[:70].strip("-_. ")
    return slug or "note"


def yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def route_note(config: Dict[str, Any], text: str) -> str:
    routing = config["routing"]
    default_dir = routing.get("default_dir", "00_Inbox")
    if routing.get("mode") != "auto":
        return default_dir
    text_lower = text.lower()
    for rule in routing.get("rules", []):
        for term in rule.get("terms", []):
            if term.lower() in text_lower:
                return rule["target"]
    return default_dir


def unique_note_path(vault: Path, target_dir: str, title: str) -> Path:
    date_prefix = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = f"{date_prefix}-{slugify(title)}"
    candidate = vault / target_dir / f"{base}.md"
    counter = 2
    while candidate.exists():
        candidate = vault / target_dir / f"{base}-{counter}.md"
        counter += 1
    return candidate


def make_note(
    title: str,
    source: str,
    source_type: str,
    digest: str,
    tags: List[str],
    summary: str,
    body: str,
) -> str:
    tag_lines = "\n".join(f"  - {yaml_string(tag)}" for tag in tags) or "  - inbox"
    hashtags = " ".join(f"#{tag}" for tag in tags) if tags else "#inbox"
    return f"""---
title: {yaml_string(title)}
created: {yaml_string(now_iso())}
source: {yaml_string(source)}
source_type: {yaml_string(source_type)}
content_hash: {yaml_string(digest)}
status: "processed"
tags:
{tag_lines}
---

# {title}

## 摘要

{summary}

## 标签

{hashtags}

## 正文

{body}
"""


def source_type(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    return ext or "text"


def archive_source(config: Dict[str, Any], source: Path) -> Optional[Path]:
    archive_cfg = config.get("source_archive", {})
    if not archive_cfg.get("enabled", True):
        return None
    target_dir = ROOT / archive_cfg.get("dir", "archive/sources") / datetime.now().strftime("%Y%m%d")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    counter = 2
    while target.exists():
        target = target_dir / f"{source.stem}-{counter}{source.suffix}"
        counter += 1
    shutil.copy2(source, target)
    return target


def iter_inbox_files(config: Dict[str, Any]) -> Iterable[Path]:
    inbox = path_from_config(config, "inbox")
    for path in sorted(inbox.rglob("*")):
        if not path.is_file():
            continue
        if path.name.startswith("."):
            continue
        yield path


def process_file(config: Dict[str, Any], path: Path, manifest: Dict[str, Any], force: bool) -> Tuple[str, Optional[Dict[str, Any]]]:
    raw_hash = file_hash(path)
    if not force and raw_hash in manifest["processed"]:
        return "skipped", None

    text = read_source_text(path)
    min_chars = int(config["processing"]["min_text_chars"])
    if len(text) < min_chars:
        return "too_short", None

    title = extract_title(path, text)
    digest = content_hash(text)
    keywords = extract_keywords(text, title, int(config["processing"]["keyword_count"]))
    summary = summarize(
        text,
        keywords,
        int(config["processing"]["max_summary_sentences"]),
        int(config["processing"]["max_summary_chars"]),
    )
    target_dir = route_note(config, f"{title}\n{text}")
    vault = path_from_config(config, "vault")
    note_path = unique_note_path(vault, target_dir, title)
    note = make_note(title, rel(path), source_type(path), digest, keywords, summary, text)
    note_path.write_text(note, encoding="utf-8")
    archived = archive_source(config, path)

    record = {
        "title": title,
        "source": rel(path),
        "source_archive": rel(archived) if archived else None,
        "note": rel(note_path),
        "target_dir": target_dir,
        "source_type": source_type(path),
        "file_hash": raw_hash,
        "content_hash": digest,
        "tags": keywords,
        "summary": summary,
        "created": now_iso(),
        "text": text if config["processing"].get("store_full_text_in_index", True) else text[:1200],
    }
    manifest["processed"][raw_hash] = record
    return "processed", record


def rebuild_index(config: Dict[str, Any], manifest: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if manifest is None:
        manifest = load_json(MANIFEST_FILE, {"version": 1, "processed": {}})
    records = list(manifest.get("processed", {}).values())
    records.sort(key=lambda item: item.get("created", ""), reverse=True)
    index = {
        "version": 1,
        "updated": now_iso(),
        "count": len(records),
        "records": records,
    }
    save_json(INDEX_FILE, index)
    return index


def cmd_init(args: argparse.Namespace) -> int:
    config = load_config()
    ensure_dirs(config)
    if not MANIFEST_FILE.exists():
        save_json(MANIFEST_FILE, {"version": 1, "processed": {}})
    if not INDEX_FILE.exists():
        save_json(INDEX_FILE, {"version": 1, "updated": now_iso(), "count": 0, "records": []})
    print(f"Initialized knowledge base at: {ROOT}")
    print(f"Inbox: {path_from_config(config, 'inbox')}")
    print(f"Vault:  {path_from_config(config, 'vault')}")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    config = load_config()
    ensure_dirs(config)
    manifest = load_json(MANIFEST_FILE, {"version": 1, "processed": {}})
    manifest.setdefault("processed", {})

    counts = Counter()
    errors = []
    for path in iter_inbox_files(config):
        try:
            status, record = process_file(config, path, manifest, args.force)
            counts[status] += 1
            if record:
                print(f"processed: {record['note']}")
                log_event(config, f"processed source={rel(path)} note={record['note']}")
        except Exception as exc:
            counts["error"] += 1
            errors.append((path, str(exc)))
            log_event(config, f"error source={rel(path)} error={exc}")

    save_json(MANIFEST_FILE, manifest)
    index = rebuild_index(config, manifest)

    print(
        "summary: "
        f"processed={counts['processed']} skipped={counts['skipped']} "
        f"too_short={counts['too_short']} error={counts['error']} index={index['count']}"
    )
    for path, error in errors:
        print(f"error: {rel(path)} -> {error}")
    return 1 if errors else 0


def cmd_reindex(args: argparse.Namespace) -> int:
    config = load_config()
    ensure_dirs(config)
    index = rebuild_index(config)
    print(f"Rebuilt index: {index['count']} records")
    return 0


def fetch_url(url: str) -> Tuple[str, str]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AutoKnowledgeBase/1.0 (+local knowledge workflow)",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read()
        content_type = response.headers.get("content-type", "")
    charset_match = re.search(r"charset=([\w\-]+)", content_type, re.IGNORECASE)
    charset = charset_match.group(1) if charset_match else "utf-8"
    html_text = raw.decode(charset, errors="replace")
    title_match = re.search(r"(?is)<title[^>]*>(.*?)</title>", html_text)
    title = clean_title(strip_html(title_match.group(1))) if title_match else url
    text = strip_html(html_text)
    return title, text


def cmd_add_url(args: argparse.Namespace) -> int:
    config = load_config()
    ensure_dirs(config)
    title, text = fetch_url(args.url)
    inbox_web = path_from_config(config, "inbox") / "web"
    inbox_web.mkdir(parents=True, exist_ok=True)
    source_path = inbox_web / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{slugify(title)}.md"
    source_path.write_text(
        f"# {title}\n\nSource: {args.url}\n\n{text}\n",
        encoding="utf-8",
    )
    print(f"saved: {rel(source_path)}")
    if args.no_ingest:
        return 0
    ingest_args = argparse.Namespace(force=False)
    return cmd_ingest(ingest_args)


def score_record(record: Dict[str, Any], query_tokens: List[str]) -> float:
    text = "\n".join(
        [
            record.get("title", ""),
            " ".join(record.get("tags", [])),
            record.get("summary", ""),
            record.get("text", ""),
        ]
    ).lower()
    score = 0.0
    for token in query_tokens:
        token_lower = token.lower()
        if not token_lower:
            continue
        count = text.count(token_lower)
        score += count
        if token_lower in record.get("title", "").lower():
            score += 5
        if token_lower in " ".join(record.get("tags", [])).lower():
            score += 3
    return score


def search_records(query: str, limit: int) -> List[Tuple[float, Dict[str, Any]]]:
    config = load_config()
    ensure_dirs(config)
    if not INDEX_FILE.exists():
        rebuild_index(config)
    index = load_json(INDEX_FILE, {"records": []})
    query_tokens = tokenize(query) or [query]
    results = []
    for record in index.get("records", []):
        score = score_record(record, query_tokens)
        if score > 0:
            results.append((score, record))
    results.sort(key=lambda item: (-item[0], item[1].get("title", "")))
    return results[:limit]


def cmd_search(args: argparse.Namespace) -> int:
    results = search_records(args.query, args.limit)
    if not results:
        print("No matches.")
        return 0
    for rank, (score, record) in enumerate(results, start=1):
        tags = ", ".join(record.get("tags", []))
        print(f"{rank}. {record.get('title')} (score={score:.0f})")
        print(f"   note: {record.get('note')}")
        print(f"   tags: {tags}")
        print(f"   summary: {record.get('summary')}")
    return 0


def best_snippet(text: str, query: str, width: int = 260) -> str:
    lower = text.lower()
    tokens = tokenize(query) or [query]
    positions = [lower.find(token.lower()) for token in tokens if lower.find(token.lower()) >= 0]
    if positions:
        center = min(positions)
        start = max(0, center - width // 2)
    else:
        start = 0
    snippet = text[start : start + width].strip()
    return re.sub(r"\s+", " ", snippet)


def cmd_ask(args: argparse.Namespace) -> int:
    results = search_records(args.query, args.limit)
    if not results:
        print("No matches.")
        return 0
    print(f"Query: {args.query}")
    print("Relevant notes:")
    for rank, (score, record) in enumerate(results, start=1):
        snippet = best_snippet(record.get("text", record.get("summary", "")), args.query)
        print(f"{rank}. {record.get('title')} [{record.get('note')}]")
        print(f"   {snippet}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    config = load_config()
    ensure_dirs(config)
    inbox_files = list(iter_inbox_files(config))
    notes = list(path_from_config(config, "vault").rglob("*.md"))
    index = load_json(INDEX_FILE, {"count": 0, "updated": None, "records": []})
    print(f"Root:       {ROOT}")
    print(f"Inbox:      {path_from_config(config, 'inbox')} ({len(inbox_files)} files)")
    print(f"Vault:      {path_from_config(config, 'vault')} ({len(notes)} notes)")
    print(f"Index:      {INDEX_FILE} ({index.get('count', 0)} records, updated={index.get('updated')})")
    print(f"Routing:    {config['routing'].get('mode')} -> {config['routing'].get('default_dir')}")
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    print(f"Watching inbox every {args.interval} seconds. Press Ctrl+C to stop.")
    try:
        while True:
            cmd_ingest(argparse.Namespace(force=False))
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Stopped.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local automated knowledge base for Codex + Obsidian workflows.")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Create folders and state files.")
    init.set_defaults(func=cmd_init)

    ingest = sub.add_parser("ingest", help="Process files from inbox into the Obsidian vault.")
    ingest.add_argument("--force", action="store_true", help="Process files even if the same file hash was seen before.")
    ingest.set_defaults(func=cmd_ingest)

    reindex = sub.add_parser("reindex", help="Rebuild the search index from the manifest.")
    reindex.set_defaults(func=cmd_reindex)

    add_url = sub.add_parser("add-url", help="Fetch a web page into inbox and ingest it.")
    add_url.add_argument("url")
    add_url.add_argument("--no-ingest", action="store_true")
    add_url.set_defaults(func=cmd_add_url)

    search = sub.add_parser("search", help="Search indexed notes.")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=5)
    search.set_defaults(func=cmd_search)

    ask = sub.add_parser("ask", help="Return relevant snippets from indexed notes.")
    ask.add_argument("query")
    ask.add_argument("--limit", type=int, default=5)
    ask.set_defaults(func=cmd_ask)

    status = sub.add_parser("status", help="Show system status.")
    status.set_defaults(func=cmd_status)

    watch = sub.add_parser("watch", help="Continuously ingest new inbox files.")
    watch.add_argument("--interval", type=int, default=60)
    watch.set_defaults(func=cmd_watch)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
