"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";
import { eventFailure, eventInput, type EventInput } from "./event-payload";

export type { EventInput };

export type SaveResult = { ok: true; id: string } | { ok: false; message: string; fields?: Record<string, string> };

export async function saveEvent(venueId: string, input: EventInput, eventId?: string): Promise<SaveResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  const path = `/api/v1/venues/${encodeURIComponent(venueId)}/events/${eventId ? `${encodeURIComponent(eventId)}/` : ""}`;
  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, {
      method: eventId ? "PATCH" : "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}`,
      },
      body: JSON.stringify(eventInput(input)),
      cache: "no-store",
    });
  } catch {
    return { ok: false, message: "No pudimos guardar el evento. Reintentá." };
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, ...eventFailure(data) };
  return { ok: true, id: data.id };
}
