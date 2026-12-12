"use server";

import { cookies } from "next/headers";
import { apiBase } from "@/lib/api";

export type ImageResult = { ok: true; image: { url: string; alt: string; version: string } | null } | { ok: false; message: string; fields?: Record<string, string> };

async function imageRequest(venueId: string, eventId: string, method: "POST" | "PATCH" | "DELETE", body?: FormData): Promise<ImageResult> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return { ok: false, message: "La sesión venció. Volvé a ingresar." };
  let response: Response;
  try {
    response = await fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/image/`, {
      method,
      headers: {
        "X-CSRFToken": csrf,
        Origin: new URL(apiBase).origin,
        Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}`,
      },
      body,
      cache: "no-store",
    });
  } catch {
    return { ok: false, message: "No pudimos actualizar la imagen. Reintentá." };
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) return { ok: false, message: data.message ?? "No pudimos actualizar la imagen.", fields: data.fields };
  return { ok: true, image: data.image ?? null };
}

export async function uploadEventImage(venueId: string, eventId: string, file: File, alt: string): Promise<ImageResult> {
  const body = new FormData();
  body.append("image", file);
  body.append("image_alt", alt);
  return imageRequest(venueId, eventId, "POST", body);
}

export async function deleteEventImage(venueId: string, eventId: string): Promise<ImageResult> {
  return imageRequest(venueId, eventId, "DELETE");
}

export async function updateEventImageAlt(venueId: string, eventId: string, alt: string, imageVersion: string): Promise<ImageResult> {
  const body = new FormData();
  body.append("image_alt", alt);
  body.append("image_version", imageVersion);
  return imageRequest(venueId, eventId, "PATCH", body);
}
