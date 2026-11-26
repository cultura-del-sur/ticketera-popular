import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { Performance } from "../../actions";
import type { StageResponse } from "./actions";
import { StageForm } from "./stage-form";

export default async function StagesPage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const base = `/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/`;
  const performanceResponse = await apiGet(base);
  if (!performanceResponse || performanceResponse.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a esta función.</Alert></main>;
  if (!performanceResponse.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la función.</Alert></main>;
  const stageResponse = await apiGet(`${base}sales-stages/`);
  if (!stageResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar las etapas. Reintentá actualizando la página.</Alert></main>;
  const performance = await performanceResponse.json() as Performance;
  const stages = await stageResponse.json() as StageResponse;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/performances/${performanceId}`}>Volver a la función</Link><Card className="space-y-5 p-6"><h1 className="text-2xl font-semibold">Etapas de venta</h1><StageForm venueId={id} eventId={eventId} performanceId={performanceId} timezone={performance.venue_timezone} capacity={performance.capacity} initial={stages} /></Card></main>;
}
