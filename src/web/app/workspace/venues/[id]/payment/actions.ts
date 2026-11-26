"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { apiBase } from "@/lib/api";

export async function verifyPaymentDestination(venueId: string) {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) redirect("/login");
  const response = await fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/payment-destination/verify/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Origin: new URL(apiBase).origin, Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    body: "{}", cache: "no-store",
  }).catch(() => null);
  if (!response?.ok) redirect(`/workspace/venues/${encodeURIComponent(venueId)}/payment?error=verify`);
  redirect(`/workspace/venues/${encodeURIComponent(venueId)}/payment?verified=1`);
}
