"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { apiBase } from "@/lib/api";

function cookieValue(headers: Headers, name: string): string | undefined {
  const prefix = `${name}=`;
  const line = headers.getSetCookie().find((value) => value.startsWith(prefix));
  return line?.slice(prefix.length).split(";")[0];
}

export async function signIn(formData: FormData) {
  const username = String(formData.get("username") ?? "").trim();
  const password = String(formData.get("password") ?? "");
  if (!username || !password) redirect("/login?error=1");

  const csrf = await fetch(`${apiBase}/api/v1/session/csrf/`, { cache: "no-store" }).catch(() => null);
  if (!csrf?.ok) redirect("/login?error=unavailable");
  const csrfToken = (await csrf.json() as { csrfToken: string }).csrfToken;
  const csrfCookie = cookieValue(csrf.headers, "csrftoken");
  if (!csrfCookie) redirect("/login?error=unavailable");

  const response = await fetch(`${apiBase}/api/v1/session/login/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken, Origin: new URL(apiBase).origin, Cookie: `csrftoken=${csrfCookie}` },
    body: JSON.stringify({ username, password }),
    cache: "no-store",
  }).catch(() => null);
  if (!response) redirect("/login?error=unavailable");
  if (!response.ok) redirect("/login?error=1");
  const session = cookieValue(response.headers, "sessionid");
  if (!session) redirect("/login?error=unavailable");
  const signedInCsrf = cookieValue(response.headers, "csrftoken") ?? csrfCookie;
  const jar = await cookies();
  const secure = process.env.NODE_ENV === "production";
  jar.set("sessionid", session, { httpOnly: true, sameSite: "lax", secure, path: "/" });
  jar.set("csrftoken", signedInCsrf, { httpOnly: true, sameSite: "lax", secure, path: "/" });
  redirect("/workspace");
}

export async function signOut() {
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (session && csrf) {
    await fetch(`${apiBase}/api/v1/session/logout/`, {
      method: "POST",
      headers: { Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}`, "X-CSRFToken": csrf, Origin: new URL(apiBase).origin },
      cache: "no-store",
    }).catch(() => undefined);
  }
  jar.delete("sessionid");
  jar.delete("csrftoken");
  redirect("/login");
}

export async function selectVenue(formData: FormData) {
  const venueId = String(formData.get("venueId") ?? "");
  const jar = await cookies();
  const session = jar.get("sessionid")?.value;
  const csrf = jar.get("csrftoken")?.value;
  if (!session || !csrf) redirect("/login");
  const response = await fetch(`${apiBase}/api/v1/workspace/active-venue/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrf,
      Origin: new URL(apiBase).origin,
      Cookie: `sessionid=${encodeURIComponent(session)}; csrftoken=${encodeURIComponent(csrf)}`,
    },
    body: JSON.stringify({ venueId }),
    cache: "no-store",
  }).catch(() => null);
  if (!response) redirect("/workspace?error=unavailable");
  if (response.status === 403) redirect("/workspace?error=access");
  if (!response.ok) redirect("/workspace?error=unavailable");
  redirect(`/workspace/venues/${encodeURIComponent(venueId)}`);
}
