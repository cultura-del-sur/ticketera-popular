"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type AdmissionResult =
  | { ok: true; result: "admitted" | "already_admitted"; human_code: string; admitted_at: string; buyer_name?: string; order_ticket_count?: number }
  | { ok: false; code: string; message: string };

export async function admitDoorTicket(performanceId: string, code: string): Promise<AdmissionResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, code: "access_denied", message: "La sesión venció. Volvé a ingresar." };
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/door/performances/${encodeURIComponent(performanceId)}/admissions/`, {
      method: "POST", cache: "no-store",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
      body: JSON.stringify({ code }),
      signal: AbortSignal.timeout(8000),
    });
  } catch {
    return { ok: false, code: "unconfirmed", message: "No pudimos conectar con el servidor. Reintentá con esta misma entrada." };
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, code: data.code ?? "unconfirmed", message: data.message ?? "No pudimos guardar la admisión." };
  if (data.result !== "admitted" && data.result !== "already_admitted")
    return { ok: false, code: "unconfirmed", message: "El servidor no devolvió un resultado válido." };
  return { ok: true, result: data.result, human_code: data.human_code, admitted_at: data.admitted_at,
    buyer_name: data.buyer_name, order_ticket_count: data.order_ticket_count };
}
