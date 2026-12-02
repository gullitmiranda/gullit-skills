#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["zstandard"]
# ///
"""Extract Zed agent threads (metadata + transcript) for bb migration.

Read-only access to the Zed threads SQLite DB. Messages are zstd-compressed;
decompression uses the `zstandard` module when available (uv installs it from
the PEP 723 header) and falls back to the `zstd` CLI otherwise.

Usage:
  extract_thread.py list [--folder PATH] [--limit N]
  extract_thread.py show <thread-id> [--out FILE]
  extract_thread.py show <thread-id> --metadata-only

Both commands accept --db PATH (or the ZED_THREADS_DB env var).
"""

import argparse
import json
import os
import platform
import sqlite3
import subprocess
import sys
from pathlib import Path


def default_db() -> Path:
    env = os.environ.get("ZED_THREADS_DB")
    if env:
        return Path(env).expanduser()
    home = Path.home()
    if platform.system() == "Darwin":
        return home / "Library/Application Support/Zed/threads/threads.db"
    if platform.system() == "Windows":
        return home / "AppData/Roaming/Zed/threads/threads.db"
    base = os.environ.get("XDG_DATA_HOME") or home / ".local/share"
    return Path(base) / "zed/threads/threads.db"


def decompress(blob: bytes) -> bytes:
    try:
        import zstandard

        reader = zstandard.ZstdDecompressor().stream_reader(blob)
        return reader.read()
    except ImportError:
        proc = subprocess.run(
            ["zstd", "-d", "-c"], input=blob, capture_output=True, check=True
        )
        return proc.stdout


def parse_json_column(value):
    if not value:
        return None
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return value


def parse_folders(value):
    if not value:
        return []
    parsed = parse_json_column(value)
    if isinstance(parsed, list):
        return [str(f).strip() for f in parsed if str(f).strip()]
    if isinstance(parsed, str):
        return [line.strip() for line in parsed.splitlines() if line.strip()]
    return [str(parsed)]


def open_db(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        sys.exit(f"threads DB not found: {db_path}")
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


ALL_COLS = [
    "id", "summary", "created_at", "updated_at", "parent_id",
    "worktree_branch", "folder_paths", "folder_paths_order",
    "data_type", "data",
]


def col_sql(conn: sqlite3.Connection, cols: list[str]) -> str:
    """SELECT fragment tolerating Zed schema differences between versions."""
    available = {row[1] for row in conn.execute("PRAGMA table_info(threads)")}
    return ", ".join(col if col in available else "NULL" for col in cols)


def cmd_list(args) -> None:
    conn = open_db(args.db)
    rows = conn.execute(
        f"SELECT {col_sql(conn, ALL_COLS[:8])} "
        "FROM threads ORDER BY updated_at DESC LIMIT ?",
        (args.limit,),
    ).fetchall()
    conn.close()
    out = []
    for row in rows:
        rec = {
            "id": row[0],
            "summary": row[1],
            "updated_at": row[3],
            "folders": parse_folders(row[6]),
        }
        if args.folder and not any(args.folder in f for f in rec["folders"]):
            continue
        out.append(rec)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    for rec in out:
        print(f"{rec['id']}  {rec['updated_at'][:19]}")
        print(f"    folders: {', '.join(rec['folders']) or '-'}")
        print(f"    {rec['summary'] or '(no summary)'}")


def block_text(block) -> str | None:
    """Render one message content block; return None for skipped kinds."""
    if isinstance(block, str):
        return block
    if not isinstance(block, dict):
        return f"[unknown block: {json.dumps(block)[:200]}]"
    (kind, payload), = block.items() if block else [(None, None)]
    if kind == "Text":
        return payload if isinstance(payload, str) else json.dumps(payload)
    if kind == "Thinking":
        return None
    if kind == "Mention":
        if isinstance(payload, dict):
            content = payload.get("content") or json.dumps(payload.get("uri", {}))
            return f"@{content}"
        return f"@{payload}"
    if kind == "Image":
        return "[image omitted]"
    if kind == "ToolUse":
        if isinstance(payload, dict):
            name = payload.get("name", "tool")
            raw = payload.get("raw_input") or json.dumps(payload.get("input", {}))
            return f"[tool call: {name} {raw}]"
        return f"[tool call: {payload}]"
    return f"[{kind}: {json.dumps(payload)[:200]}]"


def render_transcript(messages) -> str:
    lines = []
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        (role, payload), = msg.items()
        if role not in ("User", "Agent") or not isinstance(payload, dict):
            continue
        lines.append(f"## {role}")
        for block in payload.get("content", []):
            text = block_text(block)
            if text:
                lines.append(text)
        lines.append("")
    return "\n".join(lines)


def cmd_show(args) -> None:
    conn = open_db(args.db)
    row = conn.execute(
        f"SELECT {col_sql(conn, ALL_COLS)} FROM threads WHERE id = ?",
        (args.thread_id,),
    ).fetchone()
    conn.close()
    if row is None:
        sys.exit(f"thread not found: {args.thread_id}")
    blob = json.loads(decompress(row[9]).decode("utf-8", errors="replace"))
    metadata = {
        "id": row[0],
        "title": row[1] or blob.get("title"),
        "created_at": row[2],
        "updated_at": row[3],
        "parent_id": row[4],
        "worktree_branch": row[5],
        "folders": parse_folders(row[6]),
        "messages": len(blob.get("messages", [])),
    }
    if args.metadata_only:
        print(json.dumps(metadata, ensure_ascii=False, indent=2))
        return
    transcript = render_transcript(blob.get("messages", []))
    if args.out:
        out_path = Path(args.out).expanduser()
        out_path.write_text(transcript, encoding="utf-8")
        result = {"metadata": metadata, "transcript_path": str(out_path),
                  "transcript_chars": len(transcript)}
    else:
        result = {"metadata": metadata, "transcript_chars": len(transcript),
                  "transcript": transcript}
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=default_db(),
                        help="threads.db path (default: ZED_THREADS_DB or platform default)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    lst = sub.add_parser("list", help="list recent threads, newest first")
    lst.add_argument("--folder", help="only threads whose folders contain this path fragment")
    lst.add_argument("--limit", type=int, default=15)
    lst.add_argument("--json", action="store_true")
    lst.set_defaults(func=cmd_list)
    show = sub.add_parser("show", help="dump metadata and transcript")
    show.add_argument("thread_id")
    show.add_argument("--out", help="write transcript to this file instead of stdout")
    show.add_argument("--metadata-only", action="store_true")
    show.set_defaults(func=cmd_show)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
