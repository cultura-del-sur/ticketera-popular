import { money } from "@/lib/money";
import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { PublicArtwork } from "@/components/public-artwork";
import { offerLabel, type PublicEvent, type PublicPerformance } from "@/lib/public-offers";
import { performanceDate } from "@/app/venues/public-format";

type Preview = { backHref: string; manageBase: string; eventStatus: string; performanceStatuses: Record<string, string> };

function publicationLabel(state: string) {
  return ({ draft: "Borrador privado", scheduled: "Publicación programada", public: "Público", hidden: "Despublicado" } as Record<string, string>)[state] ?? "Estado sin confirmar";
}

export function EventShowcase({ event, venueSlug, preview }: { event: PublicEvent; venueSlug: string; preview?: Preview }) {
  const upcoming = event.performances.filter((performance) => performance.upcoming);
  const past = event.performances.filter((performance) => !performance.upcoming);
  const row = (performance: PublicPerformance) => {
    const date = performanceDate(performance);
    const state = preview?.performanceStatuses[performance.id];
    return <li key={performance.id}><div className="public-performance-row"><div className="public-date"><strong>{date.day}</strong><span>{date.month}</span></div><div className="public-performance-info"><span className="public-availability" data-state={state && state !== "public" ? "not_yet_open" : performance.availability.state}>{state && state !== "public" ? publicationLabel(state) : offerLabel(performance.availability.state)}</span><h3>{date.weekday} · {date.time} h</h3><p>Horario local del espacio</p>{performance.availability.next_opens_at && <p>Próxima apertura: {new Date(performance.availability.next_opens_at).toLocaleString("es-AR", { timeZone: performance.venue_timezone })}</p>}</div><div className="public-performance-action">{performance.availability.state === "available" && performance.availability.price !== null && <><strong>Desde {money(performance.availability.price)}</strong><small>Cargo de servicio {money(event.service_charge)}</small></>}<Link className="public-button public-button-secondary" href={preview ? `${preview.manageBase}/performances/${performance.id}` : `/venues/${venueSlug}/events/${event.id}/performances/${performance.id}`}>{preview ? "Administrar función" : "Ver función"} <span aria-hidden="true">↗</span></Link></div></div></li>;
  };
  return <main className="ticket-public">
    {preview && <aside className="public-preview-banner" aria-label="Vista previa privada"><div><strong>Vista previa · {publicationLabel(preview.eventStatus)}</strong><p>Así se vería la ficha del evento. Esta página solo está disponible para personas con acceso al espacio; las acciones de compra no están habilitadas aquí.</p></div><Link href={preview.backHref}>Volver a la edición ↗</Link></aside>}
    {!preview && <Link className="public-back" href={`/venues/${venueSlug}`}>← Volver al espacio</Link>}
    <header className="public-hero">
      <div className="public-hero-copy"><p className="public-eyebrow">En escena · Ticketera Popular</p><h1 className="public-title public-title-small">{event.title}</h1><p className="public-lead">{event.description}</p>{event.artists.length > 0 && <p className="public-venue-name">Con {event.artists.map((artist) => artist.name).join(", ")}</p>}<a className="public-button public-button-accent" href="#funciones">{preview ? "Ver funciones" : "Elegir función"} <span aria-hidden="true">↓</span></a></div>
      <div className="public-hero-art"><PublicArtwork title={event.title} image={event.image ?? undefined} /></div>
    </header>
    <section id="funciones" aria-labelledby="functions-title"><div className="public-section-head"><div><p className="public-eyebrow">Nos encontramos</p><h2 id="functions-title" className="public-subtitle">Elegí una función</h2></div><p>Horarios del espacio</p></div>
      {event.performances.length === 0 ? <Alert>{preview ? "Este evento todavía no tiene funciones configuradas." : "Este evento todavía no tiene funciones públicas."}</Alert> : <>
        {upcoming.length === 0 ? <Alert>Sin funciones próximas.</Alert> : <ul className="public-performance-list">{upcoming.map(row)}</ul>}
        {past.length > 0 && <details className="public-past-performances"><summary>Ver funciones pasadas ({past.length})</summary><ul className="public-performance-list">{past.map(row)}</ul></details>}
      </>}
    </section>
  </main>;
}
