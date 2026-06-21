from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

import httpx
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)


class TranscriptError(Exception):
    pass


@dataclass
class VideoTranscript:
    video_id: str
    url: str
    title: str
    language: str
    text: str
    duration_seconds: float


_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(url: str) -> str:
    if _VIDEO_ID_RE.match(url):
        return url

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().lstrip("www.")

    if host == "youtu.be":
        vid = parsed.path.lstrip("/").split("/")[0]
        if _VIDEO_ID_RE.match(vid):
            return vid

    if host.endswith("youtube.com") or host == "youtube.com":
        if parsed.path == "/watch":
            vid = parse_qs(parsed.query).get("v", [None])[0]
            if vid and _VIDEO_ID_RE.match(vid):
                return vid
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2 and parts[0] in {"shorts", "embed", "v", "live"}:
            if _VIDEO_ID_RE.match(parts[1]):
                return parts[1]

    raise TranscriptError(f"Could not extract a YouTube video ID from URL: {url!r}")


def fetch_title(url: str, video_id: str) -> str:
    oembed = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    try:
        with httpx.Client(timeout=10.0, follow_redirects=True) as client:
            r = client.get(oembed)
            r.raise_for_status()
            data = r.json()
            title = data.get("title")
            if title:
                return title
    except Exception:
        pass
    return f"YouTube Video {video_id}"


def _pick_transcript(video_id: str):
    transcripts = YouTubeTranscriptApi().list(video_id)

    for lang in ("en", "en-US", "en-GB"):
        try:
            return transcripts.find_manually_created_transcript([lang])
        except NoTranscriptFound:
            continue

    for lang in ("en", "en-US", "en-GB"):
        try:
            return transcripts.find_generated_transcript([lang])
        except NoTranscriptFound:
            continue

    for t in transcripts:
        if t.is_translatable:
            try:
                return t.translate("en")
            except Exception:
                continue
        return t

    raise NoTranscriptFound(video_id, ["en"], None)


def fetch(url: str) -> VideoTranscript:
    video_id = extract_video_id(url)
    try:
        transcript_obj = _pick_transcript(video_id)
        entries = transcript_obj.fetch()
        language = getattr(transcript_obj, "language_code", "en")
    except TranscriptsDisabled as e:
        raise TranscriptError(
            f"Subtitles are disabled for video {video_id}. (TODO: implement audio-fallback transcription.)"
        ) from e
    except NoTranscriptFound as e:
        raise TranscriptError(
            f"No transcripts found for video {video_id}. (TODO: implement audio-fallback transcription.)"
        ) from e
    except VideoUnavailable as e:
        raise TranscriptError(f"Video {video_id} is unavailable.") from e

    text_parts = []
    duration = 0.0
    for entry in entries:
        text = getattr(entry, "text", None) if not isinstance(entry, dict) else entry.get("text", "")
        start = getattr(entry, "start", 0.0) if not isinstance(entry, dict) else entry.get("start", 0.0)
        dur = getattr(entry, "duration", 0.0) if not isinstance(entry, dict) else entry.get("duration", 0.0)
        text_parts.append((text or "").replace("\n", " "))
        duration = max(duration, (start or 0.0) + (dur or 0.0))

    text = " ".join(p.strip() for p in text_parts if p.strip())
    title = fetch_title(url, video_id)

    return VideoTranscript(
        video_id=video_id,
        url=url,
        title=title,
        language=language,
        text=text,
        duration_seconds=duration,
    )
