import { money } from "@/lib/money";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { publicApiGet } from "@/lib/api";
import { offerLabel, type PublicEvent } from "@/lib/public-offers";
import { performanceDate } from "../../../../../public-format";

export default async function PublicPerformancePage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="ticket-public"><Alert>Esta función no está disponible.</Alert></main>;
  if (!response.ok) return <main className="ticket-public"><Alert>No pudimos cargar la función. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as PublicEvent;
  if (event.venue_slug !== id) redirect(`/venues/${event.venue_slug}/events/${eventId}/performances/${performanceId}`);
  const performance = event.performances.find((item) => item.id === performanceId);
  if (!performance) return <main className="ticket-public"><Alert>Esta función no está disponible.</Alert></main>;
  const date = performanceDate(performance);
  return <main className="ticket-public">
    <Link className="public-back" href={`/venues/${event.venue_slug}/events/${eventId}`}>← Volver a {event.title}</Link>
    <header className="public-checkout-intro"><p className="public-eyebrow">Tu próxima salida</p><h1 className="public-title public-title-small">{event.title}</h1><p className="public-lead">{date.weekday} {date.day} de {date.month} · {date.time} h · {performance.venue_timezone}</p></header>
    <section className="public-offer-card" aria-label="Disponibilidad de la función"><span className="public-tag">Función</span><h2>{date.weekday} {date.day} · {date.time} h</h2><p role="status" className="public-availability" data-state={performance.availability.state}>{offerLabel(performance.availability.state)}</p>
      {performance.availability.state === "available" && performance.availability.price !== null && <><p className="public-offer-price"><span>Precio base por entrada</span><strong>{money(performance.availability.price)}</strong></p><p className="public-offer-price"><span>Cargo de servicio por entrada</span><strong>{money(event.service_charge)}</strong></p><Link className="public-button public-button-accent" href={`/venues/${event.venue_slug}/events/${eventId}/performances/${performanceId}/quote`}>Revisar precio completo <span aria-hidden="true">↗</span></Link><p className="public-offer-note">El total, incluidos descuentos y cargos de servicio, se muestra antes de reservar.</p></>}
      {performance.availability.next_opens_at && <p className="public-offer-note">Próxima apertura: {new Date(performance.availability.next_opens_at).toLocaleString("es-AR", { timeZone: performance.venue_timezone })} ({performance.venue_timezone})</p>}
    </section>
  </main>;
}
