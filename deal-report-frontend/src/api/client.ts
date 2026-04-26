import type {
  DiagnosticsResponse,
  HistoryResponse,
  Me,
  PushResponse,
  ReportPayload,
} from "./types";

const BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!r.ok) {
    const text = await r.text();
    throw new ApiError(r.status, text || r.statusText);
  }
  return (await r.json()) as T;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export const api = {
  loginUrl(returnTo: string): string {
    return `${BASE}/auth/login?redirect=${encodeURIComponent(returnTo)}`;
  },
  logout: () => req<{ ok: boolean }>("/auth/logout", { method: "POST" }),
  me: () => req<Me>("/api/me"),
  data: (quarter: string, fresh = false) =>
    req<ReportPayload>(`/api/data?quarter=${encodeURIComponent(quarter)}&fresh=${fresh}`),
  pushDryRun: (quarter: string) =>
    req<PushResponse>("/api/push", {
      method: "POST",
      body: JSON.stringify({ quarter, dry_run: true }),
    }),
  push: (quarter: string) =>
    req<PushResponse>("/api/push", {
      method: "POST",
      body: JSON.stringify({ quarter, dry_run: false }),
    }),
  diagnostics: () => req<DiagnosticsResponse>("/api/diagnostics"),
  history: () => req<HistoryResponse>("/api/history"),
};
