"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type HeldOrder = { id: string; status: "held" | "expired" | "issued"; expires_at: string; quantity: number; price: { total_minor: number; payment_required: boolean } };
export type ReserveResult = { ok: true; order: HeldOrder } | { ok: false; code: string; message: string; fields?: Record<string, string> };

export async function reserveOrder(performanceId: string, quoteToken: string, buyerName: string, buyerEmail: string, idempotencyKey: string): Promise<ReserveResult> {
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/public/performances/${encodeURIComponent(performanceId)}/orders/`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quote_token: quoteToken, buyer_name: buyerName, buyer_email: buyerEmail, idempotency_key: idempotencyKey }),
      cache: "no-store",
    });
  } catch { return { ok: false, code: "unavailable", message: "No pudimos confirmar la reserva. Reintentá con los mismos datos." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, code: data.code ?? "unavailable", message: data.message ?? "No pudimos reservar las entradas.", fields: data.fields };
  if (typeof data.id !== "string" || typeof data.access_token !== "string") return { ok: false, code: "unavailable", message: "No pudimos confirmar la reserva. Reintentá." };
  const jar = await cookies();
  jar.set(`order_access_${data.id}`, data.access_token, { httpOnly: true, sameSite: "lax", secure: process.env.NODE_ENV === "production", path: "/", maxAge: 60 * 60 * 24 * 30 });
  return { ok: true, order: { id: data.id, status: data.status, expires_at: data.expires_at, quantity: data.quantity, price: data.price } };
}
