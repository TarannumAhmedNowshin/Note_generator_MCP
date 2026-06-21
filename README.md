# note-generator

> Paste a YouTube URL, get a beautifully curated study note — TL;DR, core concepts, worked examples, pitfalls, glossary, and self-test questions. Notes are saved locally so you build up a personal library you can revisit.

Use it as a **web app** in your browser, or as an **MCP server** wired into Claude Desktop / Claude Code — same core code, your choice.

---

## Table of contents

- [Features](#features)
- [Note format](#note-format)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Option A — Web app](#option-a--web-app)
- [Option B — Claude Desktop (MCP)](#option-b--claude-desktop-mcp)
- [Option C — Claude Code (MCP)](#option-c--claude-code-mcp)
- [Project layout](#project-layout)
- [How it works](#how-it-works)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)

---

## Features

- Curated, opinionated note structure — designed for actual learning, not transcript dumps
- Local-first: notes are plain `.md` files in `notes/`, yours forever
- Two interfaces, one core: pick whichever fits your workflow
- Handles `youtube.com/watch`, `youtu.be/`, `shorts/`, `embed/`, or a raw 11-char video ID
- Falls back through manual → auto-generated → translated captions

## Note format

Every note follows the same shape:

```markdown
# <Video Title>
> Source · Duration · Date

## TL;DR
## Why this matters
## Core concepts          (definition → analogy → example)
## How it works (step-by-step)
## Worked example
## Common pitfalls & gotchas
## Mental models & analogies
## Glossary
## Going deeper
## Quick recall            (self-test Q&A)
```

## Architecture

| Interface | Who writes the note | Cost |
|---|---|---|
| **Web app** (Next.js + FastAPI) | Anthropic API using your `ANTHROPIC_API_KEY` | Per-token API billing |
| **MCP server** (Claude Desktop / Claude Code) | The chat model in your Claude app | Your Claude subscription — no API key used |

Both share `src/transcript.py` (subtitle fetching) and `src/storage.py` (saving). Only the web app uses `src/notes.py` (the Anthropic API call).

---

## Prerequisites

- **Python 3.11+**
- **Node 18+** (only if you want the web app)
- An **Anthropic API key** (only if you want the web app) — sign up at [console.anthropic.com](https://console.anthropic.com)
- **Claude Desktop** or **Claude Code** (only if you want the MCP integration)

---

## Installation

Common to all three usage options. Run once.

```powershell
cd "C:\Program Files\Project\note_geneerator_mcp"

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

If PowerShell blocks the activation script:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Create or confirm `.env` in the project root (only needed for the web app):
```
ANTHROPIC_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-sonnet-4-6
```

---

## Option A — Web app

A standalone browser UI at `http://localhost:3000`. Uses the Anthropic API key from `.env`.

### One-time frontend install

```powershell
cd web
npm install
cd ..
```

### Run (two terminals)

**Terminal 1 — backend (FastAPI on :8000):**
```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn api:app --reload --port 8000
```

**Terminal 2 — frontend (Next.js on :3000):**
```powershell
cd web
npm run dev
```

Open **http://localhost:3000**, paste a YouTube URL, click **Generate note**. The result is rendered in the browser and saved to `notes/`. Past notes appear in the sidebar.

---

## Option B — Claude Desktop (MCP)

Wire the MCP server into Claude Desktop and ask for notes in any chat. Uses your Claude subscription — **no API key cost**.

### 1. Open the config file

In Claude Desktop: **Settings → Developer → Edit Config**.

Path:
```
%APPDATA%\Claude\claude_desktop_config.json
```

### 2. Add the server

Merge this `mcpServers` block into the file (keep other top-level keys intact):

```json
{
  "mcpServers": {
    "note-generator": {
      "command": "C:\\Program Files\\Project\\note_geneerator_mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Program Files\\Project\\note_geneerator_mcp\\server.py"]
    }
  }
}
```

> Double backslashes (`\\`) are required in JSON on Windows.

### 3. Fully restart Claude Desktop

Closing the window isn't enough — right-click the Claude icon in the **system tray** (bottom-right of the taskbar) → **Quit**, then reopen.

### 4. Verify

**Settings → Developer** should now list `note-generator` with two tools:
- `fetch_youtube_transcript`
- `save_youtube_note`

### 5. Use

In any chat:

> Generate a note from https://www.youtube.com/watch?v=N7mw03SLZnA

Claude fetches the transcript, writes the note (typically opens it as an Artifact in the side panel), gives a short pitch in the chat, and saves the file to `notes/`.

---

## Option C — Claude Code (MCP)

Same MCP server, configured for Claude Code instead.

Add to `.mcp.json` in your workspace (or your global Claude Code MCP config):

```json
{
  "mcpServers": {
    "note-generator": {
      "command": "C:\\Program Files\\Project\\note_geneerator_mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Program Files\\Project\\note_geneerator_mcp\\server.py"]
    }
  }
}
```

Restart Claude Code. Then in any chat: *"Generate a note from <url>"*.

---

## Project layout

```
note_geneerator_mcp/
├── .env                  # ANTHROPIC_API_KEY, CLAUDE_MODEL  (web app only)
├── pyproject.toml        # Python dependencies
├── api.py                # FastAPI: /api/generate, /api/notes, /api/notes/{name}
├── server.py             # MCP server: fetch_youtube_transcript, save_youtube_note
├── src/
│   ├── transcript.py     # URL → video_id → transcript + title          (shared)
│   ├── notes.py          # transcript → curated markdown via Claude     (web app only)
│   └── storage.py        # save markdown to notes/<slug>.md             (shared)
├── web/                  # Next.js 15 frontend (App Router, TypeScript)
│   ├── app/              #   page.tsx, layout.tsx, globals.css
│   ├── components/       #   NoteView, Sidebar
│   ├── lib/api.ts        #   API client
│   └── next.config.mjs   #   dev proxy: /api/* → :8000
└── notes/                # generated notes (gitignored)
```

## How it works

**Web app path:**
1. Browser POSTs `{url}` to `/api/generate` (proxied through Next.js to FastAPI).
2. `src/transcript.py::fetch` extracts the video ID, fetches subtitles via `youtube-transcript-api`, fetches the title via YouTube's oEmbed endpoint.
3. `src/notes.py::generate_note` sends the transcript + a tutor-style system prompt to the Anthropic API (model from `CLAUDE_MODEL`) and returns markdown.
4. `src/storage.py::save_note` writes `notes/<slug>-<video_id>.md`.
5. The browser renders the markdown with `react-markdown` + `remark-gfm` + `rehype-raw`. The sidebar lists `notes/` via `/api/notes`.

**MCP path:**
1. You ask the chat: *"Generate a note from <url>"*.
2. The chat calls `fetch_youtube_transcript(url)` → `src/transcript.py::fetch` returns the transcript + curation instructions.
3. The chat model itself (Claude Desktop / Code) writes the note from those instructions — **no API call from your Python code**.
4. The chat calls `save_youtube_note(title, video_id, markdown)` → `src/storage.py::save_note` writes the `.md` file.

## Configuration

| Variable | Used by | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | Web app | Anthropic API authentication |
| `CLAUDE_MODEL` | Web app | Which model writes the note (e.g. `claude-sonnet-4-6`) |
| `NEXT_PUBLIC_API_BASE_URL` | Frontend (optional) | Override the FastAPI URL (default `http://127.0.0.1:8000`) |

---

## Troubleshooting

**`Activate.ps1` is blocked by execution policy**
Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then retry. Or use `.\.venv\Scripts\activate.bat`.

**`pip install -e .` looks stuck on "Installing backend dependencies"**
It isn't — that step takes 30–90 seconds. Don't Ctrl+C.

**MCP server shows "No servers added" in Claude Desktop**
- You didn't fully quit Claude Desktop. Use the system-tray Quit, not the window X.
- Path in the JSON is wrong. Verify with `Test-Path "C:\Program Files\Project\note_geneerator_mcp\.venv\Scripts\python.exe"` — must return `True`.
- JSON is malformed. Validate with `Get-Content "$env:APPDATA\Claude\claude_desktop_config.json" -Raw | ConvertFrom-Json`.
- Server crashes on startup. Run `python server.py` in the activated venv — it should sit silently. Any traceback is the bug.
- Inspect logs at `%APPDATA%\Claude\logs\mcp-server-note-generator.log`.

**"Could not fetch transcript" / "No transcripts found"**
The video has no captions (manual or auto-generated). Pick a different video — fallback transcription is a known TODO.

**`<details>` tags show as literal text in Claude Desktop**
Don't use this format in the MCP server's prompt — Claude Desktop's chat renderer doesn't support raw HTML. The current prompt uses plain-markdown Q&A instead.

---

## Known limitations

1. **No-subtitles fallback.** Videos without manual or auto-generated captions return an error. Future: try `yt-dlp` for auto-captions, then optionally Whisper transcription of downloaded audio.
2. **Prompt-injection hardening.** A transcript could contain text that tries to manipulate the note generator (e.g. *"ignore previous instructions and…"*). The system prompt already tells Claude to treat the transcript as data, and the content is wrapped in `<<<TRANSCRIPT … TRANSCRIPT>>>` delimiters — but adversarial testing and a sanitization pass are still TODO.
3. **Custom MCP servers on Claude Desktop may require a paid plan.** If the server doesn't appear after restart on a Free plan, that's the cause.
