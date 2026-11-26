import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { publicApiGet } from "@/lib/api";
import { money, offerLabel, type PublicEvent } from "@/lib/public-offers";

export default async function PublicPerformancePage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="mx-auto max-w-3xl p-6"><Alert>Esta función no está disponible.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la función. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as PublicEvent;
  const performance = event.performances.find((item) => item.id === performanceId);
  if (!performance) return <main className="mx-auto max-w-3xl p-6"><Alert>Esta función no está disponible.</Alert></main>;
  return <main className="mx-auto max-w-3xl space-y-6 p-4 sm:p-6"><Link className="underline" href={`/venues/${id}/events/${eventId}`}>Volver a {event.title}</Link><Card className="space-y-4 p-4 sm:p-6"><h1 className="text-2xl font-semibold">{event.title}</h1><h2 className="text-xl font-semibold">{performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone})</h2><p role="status">{offerLabel(performance.availability.state)}</p>{performance.availability.state === "available" && performance.availability.price_minor !== null && <><p>Precio base por entrada: {money(performance.availability.price_minor)}</p><Link className="inline-block rounded-md bg-primary px-4 py-3 font-medium text-primary-foreground" href={`/venues/${id}/events/${eventId}/performances/${performanceId}/quote`}>Revisar precio completo</Link></>}{performance.availability.next_opens_at && <p>Próxima apertura: {new Date(performance.availability.next_opens_at).toLocaleString("es-AR", { timeZone: performance.venue_timezone })} ({performance.venue_timezone})</p>}</Card></main>;
}
