import { NextRequest } from "next/server";
import { downloadSales } from "@/lib/sales-export";

export async function GET(request: NextRequest, { params }: { params: Promise<{ eventId: string }> }) {
  const { eventId } = await params;
  return downloadSales(request,
    `/artists/events/${encodeURIComponent(eventId)}/sales/export/`,
    `/workspace/artist/events/${encodeURIComponent(eventId)}/sales`);
}
