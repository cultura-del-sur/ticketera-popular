import { NextRequest } from "next/server";
import { downloadSales } from "@/lib/sales-export";

export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  return downloadSales(request,
    `/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/sales/export/`,
    `/workspace/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/sales`);
}
