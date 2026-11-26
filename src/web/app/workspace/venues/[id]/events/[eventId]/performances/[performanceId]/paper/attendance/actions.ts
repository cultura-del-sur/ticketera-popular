"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type Admission = { id: string; admitted_at: string; recorded_at: string; recorded_by: string };
export type Row = { ticket_id: string; buyer_name: string; human_code: string; position: number; order_quantity: number; admission: Admission | null };
export type AttendanceStatus = { performance_id: string; snapshot_id: string; snapshot_generated_at: string; venue_timezone: string; event_title: string; rows: Row[] };
export type Outcome = { ticket_id: string; result: "saved" | "already_recorded" | "duplicate_in_batch" | "invalid"; admission_id?: string; admitted_at?: string; recorded_at?: string; recorded_by?: string };
type Result = { ok: true; data: { batch_id: string; outcomes: Outcome[] } } | { ok: false; message: string };

export async function savePaperAttendance(venueId: string, eventId: string, performanceId: string, body: { idempotency_key: string; actual_entry_at: string; ticket_ids: string[] }): Promise<Result> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "Sin guardar: iniciá sesión y reintentá." };
  const response = await fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/paper/attendance/`, {
    method: "POST", cache: "no-store", signal: AbortSignal.timeout(8000),
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin,
      Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    body: JSON.stringify(body),
  }).catch(() => null);
  if (!response) return { ok: false, message: "Sin guardar: no hubo conexión. Conservamos las marcas para reintentar." };
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "Sin guardar: reintentá." };
  if (!data.batch_id || !Array.isArray(data.outcomes) || data.outcomes.length !== body.ticket_ids.length) {
    return { ok: false, message: "No pudimos confirmar el resultado. Reintentá con las mismas marcas." };
  }
  return { ok: true, data: data as { batch_id: string; outcomes: Outcome[] } };
}
