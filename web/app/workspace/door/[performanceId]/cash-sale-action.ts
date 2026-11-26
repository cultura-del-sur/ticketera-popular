"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type SavedCashSale = { id: string; performance_id: string; provenance: "connected";
  quantity: number; collected_minor: number; recorded_at: string;
  admissions: { id: string; position: number; admitted_at: string }[] };
export type CashSaleResult = { ok: true; sale: SavedCashSale } |
  { ok: false; message: string; retryable: boolean };

export async function recordCashSale(performanceId: string, input: {
  idempotency_key: string; quantity: number; collected_minor: number;
}): Promise<CashSaleResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar.", retryable: false };
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/door/performances/${encodeURIComponent(performanceId)}/cash-sales/`, {
      method: "POST", cache: "no-store", body: JSON.stringify(input),
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    });
  } catch {
    return { ok: false, message: "No pudimos confirmar si la venta se guardó. Reintentá con los mismos datos.", retryable: true };
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return {
    ok: false,
    message: typeof data.message === "string" ? data.message : "No pudimos confirmar la venta. Reintentá.",
    retryable: response.status >= 500 || response.status === 503,
  };
  if (typeof data.id !== "string" || data.performance_id !== performanceId ||
      !Number.isInteger(data.quantity) || !Number.isInteger(data.collected_minor) ||
      !Array.isArray(data.admissions) || data.admissions.length !== data.quantity) {
    return { ok: false, message: "No pudimos confirmar la respuesta. Reintentá el mismo guardado.", retryable: true };
  }
  return { ok: true, sale: data as SavedCashSale };
}
