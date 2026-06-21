"use client";

import { FormEvent, useState } from "react";
import NoteView from "../components/NoteView";
import Sidebar from "../components/Sidebar";
import { generateNote, getNote } from "../lib/api";

export default function Page() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [markdown, setMarkdown] = useState<string | null>(null);
  const [activeFilename, setActiveFilename] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [copied, setCopied] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!url.trim() || loading) return;
    setLoading(true);
    setError(null);
    setMarkdown(null);
    setActiveFilename(null);
    try {
      const res = await generateNote(url.trim());
      setMarkdown(res.markdown);
      setActiveFilename(res.filename);
      setRefreshKey((k) => k + 1);
    } catch (e: any) {
      setError(e.message ?? "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function onSelectNote(filename: string) {
    setLoading(true);
    setError(null);
    setMarkdown(null);
    try {
      const res = await getNote(filename);
      setMarkdown(res.markdown);
      setActiveFilename(res.filename);
    } catch (e: any) {
      setError(e.message ?? "Failed to load note.");
    } finally {
      setLoading(false);
    }
  }

  function onCopy() {
    if (!markdown) return;
    navigator.clipboard.writeText(markdown).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  }

  function onDownload() {
    if (!markdown || !activeFilename) return;
    const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = activeFilename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  return (
    <div className="app">
      <Sidebar
        activeFilename={activeFilename}
        onSelect={onSelectNote}
        refreshKey={refreshKey}
      />
      <main className="main">
        <div className="topbar">
          <h1>Note Generator</h1>
        </div>
        <form className="composer" onSubmit={onSubmit}>
          <input
            type="url"
            placeholder="Paste a YouTube URL…"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            disabled={loading}
            required
          />
          <button className="btn" type="submit" disabled={loading || !url.trim()}>
            {loading ? (
              <>
                <span className="spinner" />
                Generating…
              </>
            ) : (
              "Generate note"
            )}
          </button>
        </form>
        <div className="content">
          {error && <div className="error">{error}</div>}
          {markdown && (
            <>
              <div className="toolbar">
                <button className="btn-ghost" onClick={onCopy}>
                  {copied ? "Copied!" : "Copy markdown"}
                </button>
                <button className="btn-ghost" onClick={onDownload}>
                  Download .md
                </button>
                <span className="spacer" />
                {activeFilename && (
                  <span style={{ color: "var(--muted)", fontSize: 12 }}>
                    {activeFilename}
                  </span>
                )}
              </div>
              <NoteView markdown={markdown} />
            </>
          )}
          {!markdown && !loading && !error && (
            <div className="empty">
              <h2>Paste a YouTube URL above</h2>
              <p>You'll get a curated, beautifully formatted study note in seconds.</p>
            </div>
          )}
          {loading && !markdown && (
            <div className="empty">
              <h2>
                <span className="spinner" /> Generating…
              </h2>
              <p>Fetching the transcript and asking Claude to write the note.</p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
