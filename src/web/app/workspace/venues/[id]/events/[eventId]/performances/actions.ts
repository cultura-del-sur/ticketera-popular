"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";
import type { PublicationStatus } from "../../publication-controls";

export type PerformanceInput = { starts_at_local: string; capacity: number; base_price_minor: number };
export type Performance = PerformanceInput & { id: string; event_id: string; status: string; venue_timezone: string; starts_at: string; publication_status: PublicationStatus };
export type PerformanceResult = { ok: true; id: string } | { ok: false; message: string; fields?: Record<string, string> };

export async function savePerformance(venueId: string, eventId: string, input: PerformanceInput, performanceId?: string): Promise<PerformanceResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  const base = `/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/`;
  let response: Response;
  try {
    response = await fetch(`${apiBase}${base}${performanceId ? `${encodeURIComponent(performanceId)}/` : ""}`, {
      method: performanceId ? "PATCH" : "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}`,
      },
      body: JSON.stringify(input), cache: "no-store",
    });
  } catch { return { ok: false, message: "No pudimos guardar la función. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos guardar la función.", fields: data.fields };
  return { ok: true, id: data.id };
}
