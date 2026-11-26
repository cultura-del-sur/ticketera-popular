"use server";

import { apiBase } from "@/lib/api";

export type Quote = {
  currency: "ARS";
  performance_id: string;
  stage_id: string;
  quantity: number;
  unit_original_price_minor: number;
  original_price_minor: number;
  discount_minor: number;
  service_fee_minor: number;
  total_minor: number;
  fee_kind: "fixed" | "percent";
  fee_value: number;
  coupon_id: string | null;
  coupon_code: string | null;
  coupon_kind: "fixed" | "percent" | null;
  coupon_value: number | null;
  payment_required: boolean;
  quote_token: string;
};

export type QuoteResult = { ok: true; quote: Quote } | { ok: false; code: string; message: string; availability?: { state: string } };

export async function requestQuote(performanceId: string, quantity: number, couponCode?: string): Promise<QuoteResult> {
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/public/performances/${encodeURIComponent(performanceId)}/quote/`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ quantity, ...(couponCode ? { coupon_code: couponCode } : {}) }), cache: "no-store",
    });
  } catch { return { ok: false, code: "unavailable", message: "No pudimos conectar para calcular el precio. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, code: data.code ?? "unavailable", message: data.message ?? "No pudimos calcular el precio.", availability: data.availability };
  return { ok: true, quote: data as Quote };
}

export async function validateQuote(performanceId: string, token: string): Promise<QuoteResult> {
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/public/performances/${encodeURIComponent(performanceId)}/quote/validate/`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ quote_token: token }), cache: "no-store",
    });
  } catch { return { ok: false, code: "unavailable", message: "No pudimos verificar el precio. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, code: data.code ?? "unavailable", message: data.message ?? "La cotización cambió.", availability: data.availability };
  return { ok: true, quote: data.quote as Quote };
}
