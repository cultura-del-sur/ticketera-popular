import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { PublicEventImage } from "@/components/public-event-image";
import { publicApiGet } from "@/lib/api";
import { offerLabel, type PublicEvent } from "@/lib/public-offers";

type PublicVenue = { venue: { id: string; name: string; timezone: string }; events: PublicEvent[] };

export default async function VenuePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/`);
  if (response.status === 404) return <main className="mx-auto max-w-5xl p-6"><Alert>Este espacio no está disponible.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-5xl p-6"><Alert>No pudimos cargar el espacio. Reintentá actualizando la página.</Alert></main>;
  const { venue, events } = await response.json() as PublicVenue;
  return <main className="mx-auto max-w-5xl space-y-8 p-4 sm:p-6"><header className="space-y-2"><p className="text-sm">Ticketera Popular</p><h1 className="text-3xl font-semibold">{venue.name}</h1><p>Eventos y funciones en {venue.timezone}</p></header>
    {events.length === 0 ? <Alert>Este espacio todavía no tiene eventos publicados.</Alert> : <ul className="grid gap-5 md:grid-cols-2">{events.map((event) => <li key={event.id}><Card className="h-full space-y-4 p-4 sm:p-6">{event.images[0] && <PublicEventImage url={event.images[0].url} alt={event.images[0].alt} />}<h2 className="text-xl font-semibold">{event.title}</h2><p className="line-clamp-3 whitespace-pre-wrap">{event.description}</p><p className="text-sm">{event.performances.length ? `${event.performances.length} función${event.performances.length === 1 ? "" : "es"} pública${event.performances.length === 1 ? "" : "s"}` : "Sin funciones públicas"}</p>{event.performances[0] && <p className="text-sm">Próxima función: {event.performances[0].starts_at_local.replace("T", " ")} ({event.performances[0].venue_timezone}) · {offerLabel(event.performances[0].availability.state)}</p>}<Link className="inline-block rounded-md bg-primary px-4 py-3 font-medium text-primary-foreground" href={`/venues/${venue.id}/events/${event.id}`}>Ver evento y funciones</Link></Card></li>)}</ul>}
  </main>;
}
