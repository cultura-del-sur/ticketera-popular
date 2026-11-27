import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import { EventForm, type VenueEvent } from "../event-form";
import { EventImage } from "../event-image";
import { PublicationControls } from "../publication-controls";
import type { Performance } from "./performances/actions";

export default async function EventPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/preview/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a este evento.</Alert><Link href={`/workspace/venues/${id}/events`} className="underline">Volver a eventos</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el evento. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as VenueEvent & { private: true; performances: (Performance & { availability: { state: string } })[] };
  const venueResponse = await apiGet(`/venues/${encodeURIComponent(id)}/`);
  if (!venueResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la zona horaria del espacio.</Alert></main>;
  const venue = await venueResponse.json() as { timezone: string };
  const base = `/workspace/venues/${id}/events/${event.id}`;
  const publicationLabel = { draft: "Borrador privado", scheduled: "Programado", public: "Público", hidden: "Oculto" }[event.publication_status.state];
  return <main className="workspace-event-editor-page mx-auto">
    <Link href={`/workspace/venues/${id}/events`} className="workspace-editor-back">← Volver a eventos</Link>
    <header className="workspace-editor-header">
      <div><p className="workspace-eyebrow">PROGRAMACIÓN · DETALLE DEL EVENTO</p><h1>{event.title}<span className="workspace-title-accent">.</span></h1><p>Gestioná la ficha, las funciones y la publicación desde este espacio.</p></div>
      <span className="workspace-editor-state">{publicationLabel}</span>
    </header>
    <section className="workspace-event-overview" aria-labelledby="event-overview-title">
      <div className="workspace-event-overview-copy"><p className="workspace-eyebrow">VISTA PRIVADA</p><h2 id="event-overview-title">Así se presenta tu evento</h2><p className="workspace-event-description">{event.description}</p><p className="workspace-event-artists"><strong>Artistas</strong> {event.artists.map((artist) => artist.name).join(", ")}</p><p className="workspace-event-visibility">{event.is_active ? "Evento activo" : "Evento desactivado"} · {publicationLabel}</p></div>
      {event.images.length > 0 && <div className="workspace-event-overview-image"><EventImage url={event.images[0].url} alt={event.images[0].alt || event.title} /></div>}
    </section>
    <section className="workspace-event-actions" aria-labelledby="event-tools-title">
      <div className="workspace-editor-section-title"><div><p className="workspace-eyebrow">SIGUIENTES PASOS</p><h2 id="event-tools-title">Gestionar evento</h2></div><span>Funciones, acceso y resultados</span></div>
      <div className="workspace-event-action-grid">
        <Link href={`${base}/performances`}><span>01 · PROGRAMACIÓN</span><strong>Funciones</strong><small>Fechas, cupos y etapas de venta</small><b aria-hidden="true">↗</b></Link>
        <Link href={`${base}/coupons`}><span>02 · PROMOCIÓN</span><strong>Cupones e invitaciones</strong><small>Descuentos y entradas de cortesía</small><b aria-hidden="true">↗</b></Link>
        <Link href={`${base}/artists`}><span>03 · EQUIPO</span><strong>Acceso de artistas</strong><small>Permisos de consulta de ventas</small><b aria-hidden="true">↗</b></Link>
        <Link href={`${base}/sales`}><span>04 · RESULTADOS</span><strong>Ventas de entradas</strong><small>Pedidos, recaudación y exportación</small><b aria-hidden="true">↗</b></Link>
      </div>
    </section>
    <section className="workspace-event-performances" aria-labelledby="event-performances-title">
      <div className="workspace-editor-section-title"><div><p className="workspace-eyebrow">CALENDARIO</p><h2 id="event-performances-title">Funciones</h2></div><Link href={`${base}/performances`}>Administrar funciones ↗</Link></div>
      {event.performances.length === 0 ? <p className="workspace-editor-empty">Todavía no hay funciones. Agregá una fecha para preparar la venta de entradas.</p> : <ul>{event.performances.map((performance) => <li key={performance.id}><strong>{performance.starts_at_local.replace("T", " · ")}</strong><span>{performance.venue_timezone}</span><small>{performance.publication_status.state} · Venta: {performance.availability.state}</small></li>)}</ul>}
    </section>
    <section className="workspace-event-edit-section" aria-labelledby="event-edit-title">
      <div className="workspace-editor-section-title"><div><p className="workspace-eyebrow">FICHA DEL EVENTO</p><h2 id="event-edit-title">Editar información</h2></div><span>Los cambios se guardan en esta ficha</span></div>
      <div className="workspace-editor-layout"><EventForm venueId={id} initial={event} /><aside className="workspace-editor-aside workspace-publication-aside"><PublicationControls venueId={id} eventId={eventId} timezone={venue.timezone} status={event.publication_status} /></aside></div>
    </section>
  </main>;
}
