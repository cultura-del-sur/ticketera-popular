"use server";

import { revalidatePath } from "next/cache";
import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type AssignmentResult = { ok: true } | { ok: false; message: string };

async function postAssignment(path: string, body?: object): Promise<AssignmentResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  try {
    const response = await fetch(`${apiBase}/api/v1${path}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json", "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}`,
      },
      body: JSON.stringify(body ?? {}), cache: "no-store",
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos actualizar el acceso." };
    return { ok: true };
  } catch { return { ok: false, message: "No pudimos conectar con el servidor. Reintentá." }; }
}

export async function grantArtist(venueId: string, eventId: string, username: string): Promise<AssignmentResult> {
  const result = await postAssignment(`/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/artist-access/`, { username });
  if (result.ok) revalidatePath(`/workspace/venues/${venueId}/events/${eventId}/artists`);
  return result;
}

export async function revokeArtist(venueId: string, eventId: string, assignmentId: string): Promise<AssignmentResult> {
  const result = await postAssignment(`/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/artist-access/${encodeURIComponent(assignmentId)}/revoke/`);
  if (result.ok) revalidatePath(`/workspace/venues/${venueId}/events/${eventId}/artists`);
  return result;
}
