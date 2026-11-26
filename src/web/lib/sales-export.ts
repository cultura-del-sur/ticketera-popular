import "server-only";
import { NextRequest, NextResponse } from "next/server";
import { apiGet } from "@/lib/api";

export async function downloadSales(request: NextRequest, apiPath: string, reportPath: string): Promise<Response> {
  const query = new URLSearchParams();
  const input = request.nextUrl.searchParams;
  if (input.get("performance_id")) query.set("performance_id", input.get("performance_id")!);
  if (input.get("channel")) query.set("channel", input.get("channel")!);
  const response = await apiGet(`${apiPath}${query.size ? `?${query}` : ""}`);
  if (!response?.ok) {
    const target = new URL(reportPath, request.url);
    target.searchParams.set("export_error", response?.status === 403 ? "access" : "unavailable");
    return NextResponse.redirect(target, { status: 303 });
  }
  return new Response(await response.arrayBuffer(), {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": response.headers.get("Content-Disposition") ?? "attachment; filename=ventas.csv",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    },
  });
}
