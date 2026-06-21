"use client";

import { useEffect, useState } from "react";
import { NoteSummary, listNotes } from "../lib/api";

export default function Sidebar({
  activeFilename,
  onSelect,
  refreshKey,
}: {
  activeFilename: string | null;
  onSelect: (filename: string) => void;
  refreshKey: number;
}) {
  const [notes, setNotes] = useState<NoteSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listNotes()
      .then((data) => {
        if (!cancelled) setNotes(data);
      })
      .catch((e) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, [refreshKey]);

  return (
    <aside className="sidebar">
      <h2>Your notes</h2>
      {error && <div className="error">{error}</div>}
      {!error && notes.length === 0 && (
        <div style={{ color: "var(--muted)", padding: "8px 6px", fontSize: 13 }}>
          No notes yet. Paste a YouTube URL to generate one.
        </div>
      )}
      {notes.map((n) => (
        <button
          key={n.filename}
          className={`sidebar-item ${n.filename === activeFilename ? "active" : ""}`}
          onClick={() => onSelect(n.filename)}
          title={n.filename}
        >
          {n.title}
          <span className="meta">{formatDate(n.modified_at)}</span>
        </button>
      ))}
    </aside>
  );
}

function formatDate(unixSeconds: number): string {
  const d = new Date(unixSeconds * 1000);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
