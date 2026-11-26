"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type IssuedTicket = { id: string; human_code: string; qr_token: string; status: "valid"; issued_at: string };
export type ConfirmationResult = { ok: true; tickets: IssuedTicket[] } | { ok: false; code: string; message: string };

export async function confirmInvitation(orderId: string): Promise<ConfirmationResult> {
  const token = (await cookies()).get(`order_access_${orderId}`)?.value;
  if (!token) return { ok: false, code: "access_denied", message: "No encontramos acceso a esta reserva. Volvé a la cotización." };
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/public/orders/${encodeURIComponent(orderId)}/confirm-invitation/`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ access_token: token }), cache: "no-store",
    });
  } catch { return { ok: false, code: "unavailable", message: "No pudimos confirmar la invitación. Reintentá." }; }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, code: data.code ?? "unavailable", message: data.message ?? "No pudimos confirmar la invitación." };
  return { ok: true, tickets: data.tickets as IssuedTicket[] };
}
