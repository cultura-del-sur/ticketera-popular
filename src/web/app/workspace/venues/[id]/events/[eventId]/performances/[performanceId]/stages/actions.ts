"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type StageInput = { opens_at_local: string; price_minor: number; allocation: number };
export type Stage = StageInput & { id: string; position: number; claimed_quantity: number; opens_at: string };
export type Availability = { state: string; active_stage_id: string | null; price_minor: number | null; available_quantity: number; next_opens_at: string | null };
export type StageResponse = { stages: Stage[]; availability: Availability };
export type StageResult = { ok: true; data: StageResponse } | { ok: false; message: string; fields?: Record<string, string> };

export async function saveStages(venueId: string, eventId: string, performanceId: string, stages: StageInput[]): Promise<StageResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  const path = `/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/sales-stages/`;
  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin, Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
      body: JSON.stringify({ stages }), cache: "no-store",
    });
  } catch { return { ok: false, message: "No pudimos guardar las etapas. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos guardar las etapas.", fields: data.fields };
  return { ok: true, data: data as StageResponse };
}
