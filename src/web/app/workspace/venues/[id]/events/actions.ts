"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type EventInput = {
  title: string;
  description: string;
  fee_kind: "fixed" | "percent";
  fee_value: number;
  default_price_minor: number | null;
  max_tickets_per_order: number;
  artists: { name: string; email: string }[];
  images: { url: string; alt: string }[];
  is_active?: boolean;
};

export type SaveResult = { ok: true; id: string } | { ok: false; message: string; fields?: Record<string, string> };

export async function saveEvent(venueId: string, input: EventInput, eventId?: string): Promise<SaveResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  const path = `/api/v1/venues/${encodeURIComponent(venueId)}/events/${eventId ? `${encodeURIComponent(eventId)}/` : ""}`;
  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, {
      method: eventId ? "PATCH" : "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}`,
      },
      body: JSON.stringify(input),
      cache: "no-store",
    });
  } catch {
    return { ok: false, message: "No pudimos guardar el evento. Reintentá." };
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return {
    ok: false,
    message: typeof data.message === "string" ? data.message : "No pudimos guardar el evento.",
    fields: data.fields,
  };
  return { ok: true, id: data.id };
}
