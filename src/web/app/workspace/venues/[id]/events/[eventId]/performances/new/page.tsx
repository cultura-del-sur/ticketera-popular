import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { VenueEvent } from "../../../event-form";
import { PerformanceForm } from "../performance-form";

export default async function NewPerformance({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a este evento.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el evento.</Alert></main>;
  const event = await response.json() as VenueEvent;
  const venueResponse = await apiGet(`/venues/${encodeURIComponent(id)}/`);
  if (!venueResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la zona horaria del espacio.</Alert></main>;
  const venue = await venueResponse.json() as { timezone: string };
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/performances`}>Volver a funciones</Link><Card className="space-y-5 p-6"><h1 className="text-2xl font-semibold">Agregar función a {event.title}</h1><PerformanceForm venueId={id} eventId={eventId} timezone={venue.timezone} defaultPrice={event.default_price_minor} /></Card></main>;
}
