import type { Health, PredictResponse } from "./types";

// In dev, Vite proxies /api -> http://127.0.0.1:8000 (see vite.config.ts). Override with
// VITE_API_BASE for a built/deployed bundle talking to a remote backend.
const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api";

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${path} -> HTTP ${res.status}`);
  return res.json() as Promise<T>;
}

export const api = {
  async health(): Promise<Health> {
    const res = await fetch(`${BASE}/health`);
    return res.json();
  },
  predict(text: string): Promise<PredictResponse> {
    return post<PredictResponse>("/predict", { text });
  },
  async navigatorLayer(text: string): Promise<Blob> {
    const res = await fetch(`${BASE}/navigator`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!res.ok) throw new Error(`/navigator -> HTTP ${res.status}`);
    return res.blob();
  },
};
