export type GenerateResponse = {
  title: string;
  video_id: string;
  url: string;
  filename: string;
  markdown: string;
};

export type NoteSummary = {
  filename: string;
  title: string;
  size_bytes: number;
  modified_at: number;
};

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

async function unwrap<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      if (data?.detail) detail = data.detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}

export async function generateNote(url: string): Promise<GenerateResponse> {
  const res = await fetch(`${API_BASE}/api/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  return unwrap<GenerateResponse>(res);
}

export async function listNotes(): Promise<NoteSummary[]> {
  const res = await fetch(`${API_BASE}/api/notes`);
  return unwrap<NoteSummary[]>(res);
}

export async function getNote(filename: string): Promise<{ filename: string; markdown: string }> {
  const res = await fetch(`${API_BASE}/api/notes/${encodeURIComponent(filename)}`);
  return unwrap(res);
}
