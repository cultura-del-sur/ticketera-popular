import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { EventForm, type VenueEvent } from "../event-form";
import { EventImage } from "../event-image";
import { PublicationControls } from "../publication-controls";
import type { Performance } from "./performances/actions";

export default async function EventPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/preview/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a este evento.</Alert><Link href={`/workspace/venues/${id}/events`} className="underline">Volver a eventos</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el evento. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as VenueEvent & { private: true; performances: (Performance & { availability: { state: string } })[] };
  const venueResponse = await apiGet(`/venues/${encodeURIComponent(id)}/`);
  if (!venueResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la zona horaria del espacio.</Alert></main>;
  const venue = await venueResponse.json() as { timezone: string };
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link href={`/workspace/venues/${id}/events`} className="underline">Volver a eventos</Link><Card className="space-y-5 p-6">
    <div><h1 className="text-2xl font-semibold">{event.title}</h1><p className="text-sm">Vista privada · {event.is_active ? "Activo" : "Desactivado"}</p></div>
    {event.images.length > 0 && <EventImage url={event.images[0].url} alt={event.images[0].alt || event.title} />}
    <p className="whitespace-pre-wrap">{event.description}</p>
    <p>Artistas: {event.artists.map((artist) => artist.name).join(", ")}</p>
    <section className="space-y-2"><h2 className="font-semibold">Funciones en vista privada</h2>{event.performances.length === 0 ? <p>Aún no hay funciones.</p> : <ul className="space-y-2">{event.performances.map((performance) => <li key={performance.id} className="rounded-md border p-3"><p>{performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone})</p><p>Estado: {performance.publication_status.state} · Venta: {performance.availability.state}</p></li>)}</ul>}</section>
    <PublicationControls venueId={id} eventId={eventId} timezone={venue.timezone} status={event.publication_status} />
    <Link className="inline-block font-medium underline" href={`/workspace/venues/${id}/events/${event.id}/performances`}>Administrar funciones</Link>
    <Link className="block font-medium underline" href={`/workspace/venues/${id}/events/${event.id}/coupons`}>Administrar cupones e invitaciones</Link>
    <Link className="block font-medium underline" href={`/workspace/venues/${id}/events/${event.id}/artists`}>Administrar acceso de artistas</Link>
    <Link className="block font-medium underline" href={`/workspace/venues/${id}/events/${event.id}/sales`}>Ver ventas de entradas</Link>
    <EventForm venueId={id} initial={event} />
  </Card></main>;
}
