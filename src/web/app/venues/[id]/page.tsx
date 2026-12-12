import Link from "next/link";
import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { PublicArtwork } from "@/components/public-artwork";
import { publicApiGet } from "@/lib/api";
import type { PublicEvent } from "@/lib/public-offers";
import { PublicEventCard } from "./event-card";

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
        <ul className="public-event-grid">{events.map((event) => <PublicEventCard key={event.id} event={event} venueSlug={venue.slug} />)}</ul>}
    </section>
  </main>;
}
