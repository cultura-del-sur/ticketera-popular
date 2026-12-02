"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type PublicationResult = { ok: true } | { ok: false; message: string; fields?: Record<string, string> };

export async function changePublication(venueId: string, eventId: string, action: "publish" | "hide", performanceId?: string, publishAtLocal?: string): Promise<PublicationResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  const eventBase = `/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/`;
  const path = performanceId ? `${eventBase}performances/${encodeURIComponent(performanceId)}/publication/` : `${eventBase}publication/`;
  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin, Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
      body: JSON.stringify({ action, ...(publishAtLocal ? { publish_at_local: publishAtLocal } : {}) }), cache: "no-store",
    });
  } catch { return { ok: false, message: "No pudimos guardar la publicación. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos guardar la publicación.", fields: data.fields };
  return { ok: true };
}
