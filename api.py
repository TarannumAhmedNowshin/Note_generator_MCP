from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv(Path(__file__).with_name(".env"))

from src.notes import generate_note
from src.storage import save_note
from src.transcript import TranscriptError, fetch

NOTES_DIR = Path(__file__).parent / "notes"

app = FastAPI(title="note-generator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    url: str


class GenerateResponse(BaseModel):
    title: str
    video_id: str
    url: str
    filename: str
    markdown: str


class NoteSummary(BaseModel):
    filename: str
    title: str
    size_bytes: int
    modified_at: float


@app.post("/api/generate", response_model=GenerateResponse)
def generate(req: GenerateRequest) -> GenerateResponse:
    try:
        transcript = fetch(req.url)
    except TranscriptError as e:
        raise HTTPException(status_code=400, detail=str(e))

    markdown = generate_note(transcript)
    saved_path = save_note(NOTES_DIR, transcript.title, transcript.video_id, markdown)

    return GenerateResponse(
        title=transcript.title,
        video_id=transcript.video_id,
        url=transcript.url,
        filename=saved_path.name,
        markdown=markdown,
    )


@app.get("/api/notes", response_model=list[NoteSummary])
def list_notes() -> list[NoteSummary]:
    if not NOTES_DIR.exists():
        return []
    summaries: list[NoteSummary] = []
    for path in sorted(NOTES_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True):
        title = _extract_title(path)
        stat = path.stat()
        summaries.append(
            NoteSummary(
                filename=path.name,
                title=title,
                size_bytes=stat.st_size,
                modified_at=stat.st_mtime,
            )
        )
    return summaries


@app.get("/api/notes/{filename}")
def get_note(filename: str) -> dict:
    safe = Path(filename).name
    path = NOTES_DIR / safe
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Note not found")
    return {"filename": safe, "markdown": path.read_text(encoding="utf-8")}


def _extract_title(path: Path) -> str:
    try:
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("# "):
                    return line[2:].strip()
                if line and not line.startswith(">"):
                    return line[:120]
    except Exception:
        pass
    return path.stem
