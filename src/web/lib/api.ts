import "server-only";
import { cookies } from "next/headers";
import type { VenueRole } from "@/app/workspace/roles";

export type Venue = { id: string; name: string; timezone: string };
/** A venue as the workspace lists it, with the user's role codes there (superadmin, venue_admin, artist, door). */
export type WorkspaceVenue = Venue & { roles: VenueRole[] };
export type WorkspaceState = {
  venues: WorkspaceVenue[]; activeVenue: WorkspaceVenue | null; accessLost: boolean;
  /** Venues the user reaches only as artist or door staff; never selectable as admin. */
  otherVenues: WorkspaceVenue[];
};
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
