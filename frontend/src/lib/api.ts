/** Empty in production (same origin as FastAPI). In dev it is http://localhost:8000 (see .env.development). */
export const BASE = process.env.NEXT_PUBLIC_API_URL ?? "";

/** Turn "/uploads/x.jpg" or "/api/cards/1/vcard" into a full URL for the current environment. */
export const url = (path: string) => (path.startsWith("/") ? `${BASE}${path}` : path);

type ErrBody = { detail?: string | { msg: string }[] } | null;

function errText(body: ErrBody, status: number): string {
  const d = body?.detail;
  return Array.isArray(d) ? d.map((x) => x.msg).join(", ") : d || `Request failed (${status})`;
}

export async function api<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}/api${path}`, opts);
  if (res.status === 204) return null as T;
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    /* non-JSON response */
  }
  if (!res.ok) throw new Error(errText(body as ErrBody, res.status));
  return body as T;
}

export const json = (method: string, data: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});

/** Upload with real progress: onSent() fires once the whole file has left the browser. */
export function upload<T>(path: string, form: FormData, onSent?: () => void): Promise<T> {
  return new Promise((resolve, reject) => {
    const x = new XMLHttpRequest();
    x.open("POST", `${BASE}/api${path}`);
    x.upload.onload = () => onSent?.();
    x.onerror = () => reject(new Error("Network error. Is the server running?"));
    x.onload = () => {
      let body: unknown = null;
      try {
        body = JSON.parse(x.responseText);
      } catch {
        /* ignore */
      }
      if (x.status >= 200 && x.status < 300) resolve(body as T);
      else reject(new Error(errText(body as ErrBody, x.status)));
    };
    x.send(form);
  });
}
