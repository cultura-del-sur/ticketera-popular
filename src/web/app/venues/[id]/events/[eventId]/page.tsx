import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { PublicArtwork } from "@/components/public-artwork";
import { publicApiGet } from "@/lib/api";
import { money, offerLabel, type PublicEvent } from "@/lib/public-offers";
import { performanceDate } from "../../../public-format";

export default async function PublicEventPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="ticket-public"><Alert>Este evento no está disponible.</Alert></main>;
  if (!response.ok) return <main className="ticket-public"><Alert>No pudimos cargar el evento. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as PublicEvent;
  return <main className="ticket-public">
    <Link className="public-back" href={`/venues/${id}`}>← Volver al espacio</Link>
    <header className="public-hero">
      <div className="public-hero-copy"><p className="public-eyebrow">En escena · Ticketera Popular</p><h1 className="public-title public-title-small">{event.title}</h1><p className="public-lead">{event.description}</p>{event.artists.length > 0 && <p className="public-venue-name">Con {event.artists.map((artist) => artist.name).join(", ")}</p>}<a className="public-button public-button-accent" href="#funciones">Elegir función <span aria-hidden="true">↓</span></a></div>
      <div className="public-hero-art"><PublicArtwork title={event.title} image={event.images[0]} /></div>
    </header>
    {event.images.length > 1 && <section aria-label="Más imágenes del evento" className="public-image-gallery">{event.images.slice(1).map((image) => <PublicArtwork key={image.url} title={event.title} image={image} />)}</section>}
    <section id="funciones" aria-labelledby="functions-title"><div className="public-section-head"><div><p className="public-eyebrow">Nos encontramos</p><h2 id="functions-title" className="public-subtitle">Elegí una función</h2></div><p>Horarios del espacio</p></div>
      {event.performances.length === 0 ? <Alert>Este evento todavía no tiene funciones públicas.</Alert> : <ul className="public-performance-list">{event.performances.map((performance) => {
        const date = performanceDate(performance);
        return <li key={performance.id}><div className="public-performance-row"><div className="public-date"><strong>{date.day}</strong><span>{date.month}</span></div><div className="public-performance-info"><span className="public-availability" data-state={performance.availability.state}>{offerLabel(performance.availability.state)}</span><h3>{date.weekday} · {date.time} h</h3><p>Horario local ({performance.venue_timezone})</p>{performance.availability.next_opens_at && <p>Próxima apertura: {new Date(performance.availability.next_opens_at).toLocaleString("es-AR", { timeZone: performance.venue_timezone })}</p>}</div><div className="public-performance-action">{performance.availability.state === "available" && performance.availability.price_minor !== null && <strong>Desde {money(performance.availability.price_minor)}</strong>}<Link className="public-button public-button-secondary" href={`/venues/${id}/events/${eventId}/performances/${performance.id}`}>Ver función <span aria-hidden="true">↗</span></Link></div></div></li>;
      })}</ul>}
    </section>
  </main>;
}
