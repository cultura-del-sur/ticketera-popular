"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { apiBase } from "@/lib/api";

function pagePath(venueId: string, eventId: string, performanceId: string) {
  return `/workspace/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}`;
}

async function mutate(path: string, method: "POST" | "DELETE", body?: object): Promise<Response | null> {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) return null;
  return fetch(`${apiBase}${path}`, {
    method, headers: { "Content-Type": "application/json", "X-CSRFToken": csrf,
      Origin: new URL(apiBase).origin,
      Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    body: body ? JSON.stringify(body) : undefined, cache: "no-store",
  }).catch(() => null);
}

export async function assignDoorWorker(venueId: string, eventId: string, performanceId: string, form: FormData) {
  const username = String(form.get("username") ?? "").trim();
  const base = pagePath(venueId, eventId, performanceId);
  if (!username) redirect(`${base}?door_error=username`);
  const response = await mutate(`/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/door-assignments/`, "POST", { username });
  redirect(`${base}?door_${response?.ok ? "saved" : "error"}=${response?.ok ? "1" : "assign"}`);
}

export async function revokeDoorWorker(venueId: string, eventId: string, performanceId: string, userId: number) {
  const base = pagePath(venueId, eventId, performanceId);
  const response = await mutate(`/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/door-assignments/${encodeURIComponent(userId)}/`, "DELETE");
  redirect(`${base}?door_${response?.ok ? "saved" : "error"}=${response?.ok ? "1" : "revoke"}`);
}
