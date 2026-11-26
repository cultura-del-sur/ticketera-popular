"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { apiBase } from "@/lib/api";

export async function retryDelivery(venueId: string, orderId: string, itemId: string) {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) redirect("/login");
  const path = `/workspace/venues/${encodeURIComponent(venueId)}/deliveries?order_id=${encodeURIComponent(orderId)}`;
  const response = await fetch(`${apiBase}/api/v1/venues/${encodeURIComponent(venueId)}/orders/${encodeURIComponent(orderId)}/delivery/${encodeURIComponent(itemId)}/retry/`, {
    method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf,
      Origin: new URL(apiBase).origin,
      Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}` },
    body: "{}", cache: "no-store",
  }).catch(() => null);
  redirect(`${path}&${response?.ok ? "retried=1" : "error=retry"}`);
}
