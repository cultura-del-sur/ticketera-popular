import { money } from "@/lib/money";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { PublicArtwork } from "@/components/public-artwork";
import { publicApiGet } from "@/lib/api";
import { nextPerformance, offerLabel, type PublicEvent } from "@/lib/public-offers";
import { performanceDate } from "../public-format";

type PublicVenue = { venue: { id: string; slug: string; name: string; timezone: string }; events: PublicEvent[] };

export default async function VenuePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/`);
  if (response.status === 404) return <main className="ticket-public"><Alert>Este espacio no está disponible.</Alert></main>;
  if (!response.ok) return <main className="ticket-public"><Alert>No pudimos cargar el espacio. Reintentá actualizando la página.</Alert></main>;
  const { venue, events } = await response.json() as PublicVenue;
  if (venue.slug !== id) redirect(`/venues/${venue.slug}`);
  const featured = events[0];
  return <main className="ticket-public">
    <header className={featured ? "public-hero" : "public-venue-hero"}>
      <div className="public-hero-copy">
        <p className="public-eyebrow">Agenda cultural · {venue.timezone}</p>
        <h1 className="public-title">{venue.name}</h1>
        <p className="public-lead">Un lugar para encontrarnos. Explorá los eventos y elegí la función que más te guste.</p>
        {featured && <Link className="public-button public-button-accent" href={`/venues/${venue.slug}/events/${featured.id}`}>Explorar cartelera <span aria-hidden="true">↗</span></Link>}
      </div>
      {featured && <div className="public-hero-art"><PublicArtwork title={featured.title} image={featured.image ?? undefined} /></div>}
    </header>
    <section aria-labelledby="public-agenda-title">
      <div className="public-section-head"><div><p className="public-eyebrow">En escena</p><h2 id="public-agenda-title" className="public-subtitle">Próximos encuentros</h2></div><p>{events.length} evento{events.length === 1 ? "" : "s"}</p></div>
      {events.length === 0 ? <Alert>Este espacio todavía no tiene eventos publicados.</Alert> :
        <ul className="public-event-list">{events.map((event) => {
          const next = nextPerformance(event);
          const date = next && performanceDate(next);
          return <li className="public-event-row" key={event.id}>
            <div className="public-event-row-main"><PublicArtwork title={event.title} image={event.image ?? undefined} compact /><div className="public-event-row-copy"><span className="public-tag">Evento</span><h3>{event.title}</h3><p className="line-clamp-2">{event.description}</p><div className="public-event-meta"><span>{event.performances.length} función{event.performances.length === 1 ? "" : "es"} pública{event.performances.length === 1 ? "" : "s"}</span>{date ? <span>Próxima: {date.weekday} {date.day} de {date.month} · {date.time} h</span> : event.performances.length > 0 && <span>Sin funciones próximas</span>}</div></div></div>
            <div className="public-event-row-action">{next && <><span className="public-availability" data-state={next.availability.state}>{offerLabel(next.availability.state)}</span>{next.availability.state === "available" && next.availability.price !== null && <strong>Desde {money(next.availability.price)}</strong>}</>}<Link className="public-button public-button-secondary" href={`/venues/${venue.slug}/events/${event.id}`}>Ver evento <span aria-hidden="true">↗</span></Link></div>
          </li>;
        })}</ul>}
    </section>
  </main>;
}
