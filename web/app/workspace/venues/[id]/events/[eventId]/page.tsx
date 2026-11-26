import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { EventForm, type VenueEvent } from "../event-form";
import { EventImage } from "../event-image";

export default async function EventPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a este evento.</Alert><Link href={`/workspace/venues/${id}/events`} className="underline">Volver a eventos</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el evento. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as VenueEvent;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link href={`/workspace/venues/${id}/events`} className="underline">Volver a eventos</Link><Card className="space-y-5 p-6">
    <div><h1 className="text-2xl font-semibold">{event.title}</h1><p className="text-sm">{event.status === "draft" ? "Borrador privado" : event.status} · {event.is_active ? "Activo" : "Desactivado"}</p></div>
    {event.images.length > 0 && <EventImage url={event.images[0].url} alt={event.images[0].alt || event.title} />}
    <Link className="inline-block font-medium underline" href={`/workspace/venues/${id}/events/${event.id}/performances`}>Administrar funciones</Link>
    <EventForm venueId={id} initial={event} />
  </Card></main>;
}
