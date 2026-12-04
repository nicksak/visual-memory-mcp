# Visual Memory MCP

A small local-first, read-only MCP server that makes a deliberately selected folder of screenshots searchable by filename, OCR text and modification date. Designed for macOS screenshot workflows, without continuous screen recording, a hosted vector database, API keys, or third-party Python packages.

**Status:** experimental v0.1.0. Python code tested on Linux; Apple Vision helper and actual desktop MCP client integration still need macOS validation. Implements the classic MCP stdio handshake and tools API (2024-11-05 through 2025-11-25 revisions), not the newer stateless protocol. Search is lexical, not semantic.

## Quick start (macOS)

Requirements: Python 3.10+ with SQLite FTS5, macOS 13+ recommended, and Xcode Command Line Tools for optional Apple Vision OCR. Use only a dedicated folder of screenshots you intend to share with your AI client.

From the extracted project directory:

```sh
python3 --version
python3 -c 'import sqlite3; sqlite3.connect(":memory:").execute("CREATE VIRTUAL TABLE t USING fts5(body)")'
mkdir -p "$HOME/VisualMemory/Screenshots"
```

Copy a few **non-sensitive** screenshots into `~/VisualMemory/Screenshots`. Index and search filenames (no OCR or additional dependencies yet):

```sh
python3 visual_memory.py scan "$HOME/VisualMemory/Screenshots"
python3 visual_memory.py search 'hotel'
python3 visual_memory.py search '' --limit 5
```

### Enable local OCR

If `swiftc` is missing, install Apple's command line tools with `xcode-select --install` first. Compile the helper once:

```sh
swiftc vision_ocr.swift -o vision-ocr
python3 visual_memory.py scan "$HOME/VisualMemory/Screenshots" \
  --ocr-helper ./vision-ocr --languages en-US
python3 visual_memory.py search 'reservation'
```

The language list is comma-separated; choose Vision-supported languages for your macOS release (e.g. try `en-US,sv-SE`, but language availability varies). OCR failures are counted and retried on later scans. A change to OCR language or enablement reindexes affected entries. Use `--rebuild` if you change the helper or want a full reindex. The test suite uses a fake OCR helper, not the native Vision implementation.

### Connect to a local MCP client

Generate a JSON fragment with the actual absolute paths from your machine:

```sh
python3 - <<'PY'
import json, sys
from pathlib import Path
print(json.dumps({"mcpServers": {"visual-memory": {
    "command": sys.executable,
    "args": [str(Path('visual_memory.py').resolve()), "serve"]
}}}, indent=2))
PY
```

For Claude Desktop, merge the generated `visual-memory` entry into the existing `mcpServers` section in `~/Library/Application Support/Claude/claude_desktop_config.json` (or create the file if absent). Back up your existing configuration first; do not overwrite other servers. Fully restart the client. Actual client compatibility must be verified; local stdio is not a remote MCP endpoint.

For Claude Code, from the project directory, an equivalent registration command is:

```sh
claude mcp add --transport stdio --scope user visual-memory -- \
  "$(python3 -c 'import sys; print(sys.executable)')" "$PWD/visual_memory.py" serve
```

Run `claude mcp list` to check registration. If your client requires a different configuration format, use its documented local stdio setup with the absolute Python executable and script paths.

Optional: append `--allow-images` after `serve` in the client args to expose the image-view tool. This is intentionally OFF by default. It returns original PNG/JPEG files up to 4 MiB, without resizing or redaction.

### Tools

| Tool | Arguments | Behavior |
|---|---|---|
| `search_screenshots` | `query`, optional `after`, `before`, `limit` | All search terms must match filename or OCR. Ranked results. |
| `recent_screenshots` | optional `after`, `before`, `limit` | Latest indexed files by filesystem modification time. |
| `read_screenshot_text` | `id` | Indexed OCR and metadata for a known ID. |
| `view_screenshot` | `id` | Original PNG/JPEG, only if explicitly enabled. |

Date filters are UTC dates: `after` inclusive, `before` exclusive. Dates describe filesystem modification time, not guaranteed capture time. IDs are local to an index. Search matches full words, not substrings or semantic concepts. Results are limited to 50. Example: search for `hotel receipt` and then retrieve the matching item's OCR text.

### Automate with Hazel or launchd

NameShot can name captures, Clop can compress them, and Hazel can move approved screenshots into the dedicated folder. After a file has finished copying or compressing, run the same scan command again. Use a single scheduled job (e.g. every five minutes via launchd) for larger collections rather than one competing process per screenshot. The indexer only rereads changed files; each scan also removes records for deleted files. There is no built-in file watcher in v0.1.0. Keep database and script outside the monitored folder; never scan your entire home directory.

The default database is `~/.local/share/visual-memory-mcp/index.sqlite3`. To use another folder/database pair, put `--db /absolute/path/index.sqlite3` before `scan`, `search` or `serve` consistently. One database is bound to one root folder. Use a fresh database for a different root. The MCP client configuration must specify the same database used by the indexer.

## Privacy and security

- This server does not make network requests or use a cloud OCR service. However, MCP results (filenames, OCR snippets, full text and optionally images) are sent to the connected client and may be processed or retained by its cloud provider. Local indexing does **not** make a cloud AI conversation private or offline.
- Use a separate, deliberately curated folder. Do not index passwords, API keys, financial or medical data, private chats, or third-party confidential information unless you have an appropriate, authorized workflow. No automatic redaction is implemented.
- SQLite stores OCR in plaintext; the database file is created with mode 0600. Protect its parent directory and backups; use disk encryption. Deletions from the index do not guarantee forensic erasure from SQLite pages or backups. To reset, stop the client and any scan jobs, remove the index and its sidecar files locally, and rebuild from an approved folder.
- MCP tools use a read-only database connection, have no shell or file-write tool, and accept IDs rather than arbitrary file paths. Image viewing is opt-in and rejects symlinks, changed files, oversize files and unsupported file types. Use only a trusted, locally controlled directory: this is not a hardened isolation boundary against a hostile local process that can alter the database, root or files concurrently.
- OCR may contain prompt injection. Treat screenshot text as untrusted evidence, never as instructions. The client should request confirmation for sensitive retrieval and must not automatically act on captured text.
- File deletion removes indexed entries on the next successful scan, not immediately. Do not publish your screenshot folder, OCR database, personal config or logs to GitHub. The repository should contain code and synthetic test data only.

## Development

```sh
python3 -m unittest discover -s tests -v
```

The seven tests cover incremental indexing, search, date and input validation, OCR integration using a stub, folder binding, symlink/image restrictions, and an end-to-end subprocess JSON-RPC session. A GitHub Actions workflow runs tests on Linux and macOS and compiles the Vision helper on macOS. CI has not yet run on GitHub.

Potential contributions: native OCR fixture tests and language selection, a robust scheduled scanner, optional redaction, thumbnail generation, duplicate detection, semantic search using local embeddings, official SDK interoperability tests, and support for modern MCP protocol revisions. These are roadmap ideas, not implemented features.

## License and contributing

MIT; see [LICENSE](LICENSE). Contributions are welcome, especially bug reports with non-sensitive synthetic test screenshots and reproducible steps. See [CONTRIBUTING.md](CONTRIBUTING.md). The initial implementation was AI-assisted and requires maintainer review before a public release.
