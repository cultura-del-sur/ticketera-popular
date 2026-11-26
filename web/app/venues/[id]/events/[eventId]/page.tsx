import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { PublicEventImage } from "@/components/public-event-image";
import { publicApiGet } from "@/lib/api";
import { money, offerLabel, type PublicEvent } from "@/lib/public-offers";

export default async function PublicEventPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="mx-auto max-w-4xl p-6"><Alert>Este evento no está disponible.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-4xl p-6"><Alert>No pudimos cargar el evento. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as PublicEvent;
  return <main className="mx-auto max-w-4xl space-y-8 p-4 sm:p-6"><Link className="underline" href={`/venues/${id}`}>Volver al espacio</Link><header className="space-y-4"><h1 className="text-3xl font-semibold">{event.title}</h1>{event.images.length > 0 && <div className="grid gap-3 sm:grid-cols-2">{event.images.map((item, index) => <PublicEventImage key={`${index}-${item.url}`} url={item.url} alt={item.alt} />)}</div>}<p className="whitespace-pre-wrap">{event.description}</p><p>Artistas: {event.artists.map((artist) => artist.name).join(", ")}</p></header>
    <section className="space-y-4"><h2 className="text-2xl font-semibold">Elegí una función</h2>{event.performances.length === 0 ? <Alert>Este evento todavía no tiene funciones públicas.</Alert> : <ul className="space-y-4">{event.performances.map((performance) => <li key={performance.id}><Card className="space-y-2 p-4 sm:p-6"><h3 className="text-lg font-semibold">{performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone})</h3><p>{offerLabel(performance.availability.state)}</p>{performance.availability.state === "available" && performance.availability.price_minor !== null && <p>Precio base por entrada: {money(performance.availability.price_minor)}</p>}{performance.availability.next_opens_at && <p>Próxima apertura: {new Date(performance.availability.next_opens_at).toLocaleString("es-AR", { timeZone: performance.venue_timezone })} ({performance.venue_timezone})</p>}<Link className="inline-block rounded-md border border-border px-4 py-3 font-medium underline" href={`/venues/${id}/events/${eventId}/performances/${performance.id}`}>Ver esta función</Link></Card></li>)}</ul>}</section>
  </main>;
}
