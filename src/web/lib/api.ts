import "server-only";
import { cookies } from "next/headers";

export type Venue = { id: string; name: string; timezone: string };
export type WorkspaceState = { venues: Venue[]; activeVenue: Venue | null; accessLost: boolean };
export type ApiError = { code: string; message: string };

export const apiBase = process.env.API_BASE_URL ?? "http://localhost:8000";

export async function apiGet(path: string, signal?: AbortSignal): Promise<Response | null> {
  const session = (await cookies()).get("sessionid")?.value;
  if (!session) return null;
  return fetch(`${apiBase}/api/v1${path}`, {
    headers: { Cookie: `sessionid=${encodeURIComponent(session)}` },
    cache: "no-store", signal,
  }).catch(() => new Response(null, { status: 503 }));
}

export async function publicApiGet(path: string): Promise<Response> {
  return fetch(`${apiBase}/api/v1/public${path}`, { cache: "no-store" })
    .catch(() => new Response(null, { status: 503 }));
}
