import { outcomeFromResponse, unconfirmedOutcome, type ScanOutcome } from "./outcome";

export type DoorPerformance = { id: string; event_title: string; starts_at_local: string; venue: { name: string; timezone: string } };

const rawApiBase = process.env.EXPO_PUBLIC_API_BASE_URL ?? "";
export const apiBase = rawApiBase.replace(/\/$/, "");
export const webBase = (process.env.EXPO_PUBLIC_WEB_BASE_URL ?? "").replace(/\/$/, "");

export function endpointReady(): boolean {
  try {
    const url = new URL(apiBase);
    if (!url.hostname || url.username || url.password || url.search || url.hash) return false;
    return url.protocol === "https:" || (__DEV__ && url.protocol === "http:");
  } catch { return false; }
}

async function timedFetch(url: string, options: RequestInit, timeoutMs = 8000): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try { return await fetch(url, { ...options, signal: controller.signal }); }
  finally { clearTimeout(timer); }
}

export async function signIn(username: string, password: string): Promise<{ token: string } | { error: string }> {
  try {
    const response = await timedFetch(`${apiBase}/api/v1/door/mobile-sign-in/`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const body = await response.json() as Record<string, unknown>;
    if (response.ok && typeof body.token === "string") return { token: body.token };
    return { error: response.status === 429 ? "Demasiados intentos. Reintentá más tarde." : "Usuario o contraseña incorrectos." };
  } catch { return { error: "No pudimos conectar. Revisá la red y reintentá." }; }
}

export async function listDoorPerformances(token: string): Promise<DoorPerformance[]> {
  const response = await timedFetch(`${apiBase}/api/v1/door/performances/`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error(response.status === 401 || response.status === 403 ? "access_denied" : "unavailable");
  return await response.json() as DoorPerformance[];
}

export async function submitScan(token: string, performanceId: string, code: string): Promise<ScanOutcome> {
  try {
    const response = await timedFetch(`${apiBase}/api/v1/door/performances/${encodeURIComponent(performanceId)}/admissions/`, {
      method: "POST", headers: { "Authorization": `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ code }),
    });
    const body = await response.json().catch(() => ({})) as Record<string, unknown>;
    return outcomeFromResponse(response.status, body);
  } catch (error) {
    return unconfirmedOutcome(error instanceof Error && error.name === "AbortError" ? "timeout" : "network");
  }
}
