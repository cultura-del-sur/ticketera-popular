import Link from "next/link";
import { PublicArtwork } from "@/components/public-artwork";
import { money } from "@/lib/money";
import { nextPerformance, offerLabel, type PublicEvent } from "@/lib/public-offers";
import { performanceDate } from "../public-format";

export function PublicEventCard({ event, venueSlug }: { event: PublicEvent; venueSlug: string }) {
  const next = nextPerformance(event);
  const date = next && performanceDate(next);
  const count = event.upcoming_performance_count ?? 0;
  const titleId = `public-event-${event.id}`;
  return <li className="public-event-card">
    <article aria-labelledby={titleId}>
      <PublicArtwork title={event.title} image={event.image ?? undefined} variant="card" />
      <div className="public-event-card-body">
        <h3 id={titleId}>{event.title}</h3>
        <p className="public-event-card-next">{date ? `Próxima: ${date.weekday} ${date.day} de ${date.month} · ${date.time} h` : "Sin funciones próximas"}</p>
        {count > 0 && <p className="public-event-card-count">{count === 1 ? "1 función pública" : `${count} funciones públicas`}</p>}
        <div className="public-event-card-action">
          {next && <div className="public-event-card-offer"><span className="public-availability" data-state={next.availability.state}>{offerLabel(next.availability.state)}</span>{next.availability.state === "available" && next.availability.price !== null && <strong>Desde {money(next.availability.price)}</strong>}</div>}
          <Link className="public-button public-button-secondary" href={`/venues/${venueSlug}/events/${event.id}`} aria-label={`Ver evento ${event.title}`}>Ver evento <span aria-hidden="true">↗</span></Link>
        </div>
      </div>
    </article>
  </li>;
}
