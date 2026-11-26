"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { apiBase } from "@/lib/api";

function path(venueId: string, eventId: string, performanceId: string) {
  return `/workspace/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/paper`;
}

async function confirm(venueId: string, eventId: string, performanceId: string, form: FormData, suffix: "closure" | "snapshot") {
  const base = path(venueId, eventId, performanceId);
  if (form.get("performance_id") !== performanceId || form.get("confirm") !== "on") redirect(`${base}?error=confirmation`);
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) redirect("/login");
  const response = await fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/paper/${suffix}/`, {
    method: "POST", cache: "no-store",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin,
      Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    body: JSON.stringify({ performance_id: performanceId, confirm: true }),
  }).catch(() => null);
  if (!response?.ok) redirect(`${base}?error=${suffix}`);
  redirect(suffix === "snapshot" ? `${base}/print` : `${base}?closed=1`);
}

export async function closeOnlineSales(venueId: string, eventId: string, performanceId: string, form: FormData) {
  await confirm(venueId, eventId, performanceId, form, "closure");
}

export async function lockPaperSnapshot(venueId: string, eventId: string, performanceId: string, form: FormData) {
  await confirm(venueId, eventId, performanceId, form, "snapshot");
}
