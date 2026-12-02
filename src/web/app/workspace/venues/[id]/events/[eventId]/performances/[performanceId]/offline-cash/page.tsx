import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { OfflineForm } from "./offline-form";
import type { OfflineSale } from "./actions";

type Performance = { id: string; starts_at_local: string; venue_timezone: string; capacity: number };

export default async function OfflineCashPage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const base = `/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/`;
  const response = await apiGet(base);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a esta función.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la función.</Alert></main>;
  const performance = await response.json() as Performance;
  const salesResponse = await apiGet(`${base}offline-cash-sales/`);
  const recent = salesResponse?.ok ? await salesResponse.json() as OfflineSale[] : [];
  return <main className="workspace-ops-page mx-auto space-y-5"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/performances/${performanceId}`}>Volver a la función</Link><Card className="space-y-2 p-6"><h1 className="text-2xl font-semibold">Registrar efectivo offline</h1><p>Función: {performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone}) · capacidad configurada {performance.capacity}</p></Card>{!salesResponse?.ok && <Alert>No pudimos cargar los registros recientes. Podés reintentar actualizando esta página.</Alert>}<OfflineForm venueId={id} eventId={eventId} performanceId={performanceId} performanceDay={performance.starts_at_local.slice(0, 10)} venueTimezone={performance.venue_timezone} recent={recent} /></main>;
}
