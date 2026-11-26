"use server";

import { revalidatePath } from "next/cache";
import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type RenderResult = { ok: true } | { ok: false; message: string };

export async function markPerformanceRendered(venueId: string, eventId: string, performanceId: string): Promise<RenderResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  try {
    const response = await fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/rendered/`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
      body: JSON.stringify({ performance_id: performanceId }), cache: "no-store",
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos guardar el estado. Reintentá." };
    revalidatePath(`/workspace/venues/${venueId}/events/${eventId}/sales`);
    return { ok: true };
  } catch { return { ok: false, message: "No pudimos conectar. Reintentá." }; }
}
