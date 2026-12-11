import Link from "next/link";
import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { publicApiGet } from "@/lib/api";
import { offerLabel, type PublicEvent } from "@/lib/public-offers";
import { performanceDate } from "../../../../../../public-format";
import { QuoteForm } from "./quote-form";

export default async function QuotePage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="ticket-public"><Alert>Esta oferta no está disponible.</Alert></main>;
  if (!response.ok) return <main className="ticket-public"><Alert>No pudimos cargar la oferta.</Alert></main>;
  const event = await response.json() as PublicEvent;
  if (event.venue_slug !== id) redirect(`/venues/${event.venue_slug}/events/${eventId}/performances/${performanceId}/quote`);
  const performance = event.performances.find((item) => item.id === performanceId);
  if (!performance) return <main className="ticket-public"><Alert>Esta función no está disponible.</Alert></main>;
  const offerHref = `/venues/${event.venue_slug}/events/${eventId}/performances/${performanceId}`;
  if (performance.availability.state !== "available") return <main className="ticket-public"><Alert>{offerLabel(performance.availability.state)}. No hay un precio vigente para pagar. Consultá la función antes de pedir una nueva cotización.</Alert><Link className="public-back" href={offerHref}>Revisar disponibilidad de la función</Link></main>;
  const configResponse = await publicApiGet("/config/");
  if (!configResponse.ok) return <main className="ticket-public"><Alert>No pudimos cargar el máximo de entradas por pedido.</Alert></main>;
  const { max_tickets_per_order: maxQuantity } = await configResponse.json() as { max_tickets_per_order: number };
  const date = performanceDate(performance);
  return <main className="ticket-public">
    <Link className="public-back" href={offerHref}>← Volver a la función</Link>
    <header className="public-checkout-intro"><p className="public-eyebrow">Reservá tu lugar</p><h1 className="public-title public-title-small">Revisá el precio</h1><p className="public-lead">Consultá el total y confirmá los datos antes de reservar.</p></header>
    <section className="public-checkout-card" aria-label="Cotización y reserva"><div className="public-checkout-context"><strong>{event.title}</strong><span>{date.weekday} {date.day} de {date.month} · {date.time} h · {performance.venue_timezone}</span></div><QuoteForm performanceId={performanceId} maxQuantity={maxQuantity} /></section>
  </main>;
}
