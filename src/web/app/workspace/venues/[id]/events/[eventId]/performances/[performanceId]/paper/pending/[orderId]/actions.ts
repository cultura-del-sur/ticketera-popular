"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type Decision = { id: string; choice: "admit" | "deny"; context: string; decided_by: string; decided_at: string; observed_payment_state: string; actual_admission: { id: string; quantity: number; admitted_at: string } | null };
export type CaseStatus = { performance_id: string; order_id: string; buyer_name: string; quantity: number; snapshot_id: string; snapshot_generated_at: string; snapshot_payment_state: string; current_payment_state: string; current_provider_status: string; current_checked_at: string | null; current_order_status: string; decisions: Decision[] };
type Result<T> = { ok: true; data: T } | { ok: false; message: string };

async function post(venueId: string, eventId: string, performanceId: string, orderId: string, suffix: string, body: object) {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return null;
  return fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/paper/pending/${encodeURIComponent(orderId)}/${suffix}`, {
    method: "POST", cache: "no-store", signal: AbortSignal.timeout(8000),
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin,
      Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    body: JSON.stringify(body),
  }).catch(() => null);
}

export async function refreshPendingCase(venueId: string, eventId: string, performanceId: string, orderId: string): Promise<Result<CaseStatus>> {
  const response = await post(venueId, eventId, performanceId, orderId, "refresh/", {});
  if (!response) return { ok: false, message: "Sin confirmar: no pudimos consultar el pago. Conservamos el último estado conocido." };
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos consultar el pago. Reintentá." };
  return { ok: true, data: data as CaseStatus };
}

export async function recordPendingDecision(venueId: string, eventId: string, performanceId: string, orderId: string, body: { idempotency_key: string; choice: "admit" | "deny"; entered_quantity: number; context: string }): Promise<Result<Decision>> {
  const response = await post(venueId, eventId, performanceId, orderId, "", body);
  if (!response) return { ok: false, message: "Sin guardar: no pudimos conectar. Conservamos esta decisión para reintentar." };
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "Sin guardar: no pudimos registrar la decisión." };
  if (!data.id || !data.choice) return { ok: false, message: "Sin guardar: el servidor no confirmó la decisión." };
  return { ok: true, data: data as Decision };
}
