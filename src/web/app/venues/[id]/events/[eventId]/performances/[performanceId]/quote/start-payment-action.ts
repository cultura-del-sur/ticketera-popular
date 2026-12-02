"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type PaymentStartResult = { ok: true; redirect_url: string } | { ok: false; code: string; message: string };

export async function startPayment(orderId: string): Promise<PaymentStartResult> {
  const token = (await cookies()).get(`order_access_${orderId}`)?.value;
  if (!token) return { ok: false, code: "access_denied", message: "No encontramos acceso a esta reserva." };
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/public/orders/${encodeURIComponent(orderId)}/payment/`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ access_token: token }), cache: "no-store",
    });
  } catch { return { ok: false, code: "unavailable", message: "No pudimos iniciar el pago. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, code: data.code ?? "unavailable", message: data.message ?? "No pudimos iniciar el pago." };
  if (typeof data.redirect_url !== "string") return { ok: false, code: "unavailable", message: "No recibimos el enlace de pago." };
  let url: URL;
  try { url = new URL(data.redirect_url); }
  catch { return { ok: false, code: "invalid_redirect", message: "El enlace de pago no es válido." }; }
  if (url.protocol !== "https:" || url.username || url.password || (url.port && url.port !== "443")
    || !/\.(mercadopago\.com|mercadopago\.com\.ar)$/.test(`.${url.hostname}`)) {
    return { ok: false, code: "invalid_redirect", message: "El enlace de pago no es válido." };
  }
  return { ok: true, redirect_url: data.redirect_url };
}
