"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type OfflineSale = { id: string; performance_id: string; provenance: "offline"; quantity: number;
  collected_minor: number; occurred_on: string; recorded_at: string; over_capacity_by: number;
  capacity_at_recording: number; occupied_before_recording: number;
  warning: { code: "historical_over_capacity"; over_capacity_by: number } | null;
  admissions: { id: string; position: number; admitted_at: null; admitted_on: string }[] };
export type OfflineResult = { ok: true; sale: OfflineSale } | { ok: false; message: string; retryable: boolean };

export async function recordOfflineSale(venueId: string, eventId: string, performanceId: string, input: {
  idempotency_key: string; quantity: number; collected_minor: number; occurred_on: string;
}): Promise<OfflineResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar.", retryable: false };
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/offline-cash-sales/`, {
      method: "POST", cache: "no-store", body: JSON.stringify(input),
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    });
  } catch { return { ok: false, message: "No pudimos confirmar el guardado. Reintentá con la misma clave y datos.", retryable: true }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos confirmar el guardado.", retryable: response.status >= 500 };
  if (typeof data.id !== "string" || data.performance_id !== performanceId || data.provenance !== "offline" ||
      data.occurred_on !== input.occurred_on || data.quantity !== input.quantity ||
      data.collected_minor !== input.collected_minor || !Array.isArray(data.admissions) ||
      data.admissions.length !== data.quantity) {
    return { ok: false, message: "La respuesta no confirma el guardado. Reintentá el mismo registro.", retryable: true };
  }
  return { ok: true, sale: data as OfflineSale };
}
