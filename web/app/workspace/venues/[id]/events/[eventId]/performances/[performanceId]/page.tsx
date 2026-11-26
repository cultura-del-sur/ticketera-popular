import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { Performance } from "../actions";
import { PerformanceForm } from "../performance-form";
import { PublicationControls } from "../../../publication-controls";

export default async function PerformancePage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a esta función.</Alert><Link className="underline" href="/workspace">Mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la función.</Alert></main>;
  const performance = await response.json() as Performance;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/performances`}>Volver a funciones</Link><Card className="space-y-5 p-6"><h1 className="text-2xl font-semibold">Editar función</h1><PublicationControls venueId={id} eventId={eventId} performanceId={performanceId} timezone={performance.venue_timezone} status={performance.publication_status} /><Link className="font-medium underline" href={`/workspace/venues/${id}/events/${eventId}/performances/${performanceId}/stages`}>Configurar etapas de venta</Link><PerformanceForm venueId={id} eventId={eventId} timezone={performance.venue_timezone} defaultPrice={null} initial={performance} /></Card></main>;
}
