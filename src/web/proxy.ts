import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

// Old public links use the venue UUID. Send them to the slug URL with a real HTTP redirect;
// the pages also redirect, but only after streaming has started. The private preview keeps the UUID.
export async function proxy(request: NextRequest) {
  const [, , venueRef, ...rest] = request.nextUrl.pathname.split("/");
  if (!venueRef || !UUID.test(venueRef) || rest.at(-1) === "preview") return NextResponse.next();
  const apiBase = process.env.API_BASE_URL ?? "http://localhost:8000";
  const response = await fetch(`${apiBase}/api/v1/public/venues/${encodeURIComponent(venueRef)}/`, { cache: "no-store" }).catch(() => null);
  const slug = response?.ok ? (await response.json().catch(() => null))?.venue?.slug : null;
  if (typeof slug !== "string" || !slug || slug === venueRef) return NextResponse.next();
  const url = request.nextUrl.clone();
  url.pathname = ["", "venues", encodeURIComponent(slug), ...rest].join("/");
  return NextResponse.redirect(url, 307);
}

export const config = { matcher: "/venues/:path*" };
