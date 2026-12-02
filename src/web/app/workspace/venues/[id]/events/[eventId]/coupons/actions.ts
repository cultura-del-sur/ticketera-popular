"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type CouponInput = { code: string; kind: "percent" | "fixed"; value: string | number; max_ticket_uses: number; is_active: boolean };
export type Coupon = CouponInput & { id: string; event_id: string; reserved_uses: number; redeemed_uses: number; remaining_uses: number };
export type CouponResult = { ok: true; id: string } | { ok: false; message: string; fields?: Record<string, string> };

export async function saveCoupon(venueId: string, eventId: string, input: CouponInput, couponId?: string): Promise<CouponResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  const base = `/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/coupons/`;
  let response: Response;
  try {
    response = await fetch(`${apiBase}${base}${couponId ? `${encodeURIComponent(couponId)}/` : ""}`, {
      method: couponId ? "PATCH" : "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin, Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
      body: JSON.stringify(input), cache: "no-store",
    });
  } catch { return { ok: false, message: "No pudimos guardar el cupón. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: typeof data.message === "string" ? data.message : "No pudimos guardar el cupón.", fields: data.fields };
  return { ok: true, id: data.id };
}
