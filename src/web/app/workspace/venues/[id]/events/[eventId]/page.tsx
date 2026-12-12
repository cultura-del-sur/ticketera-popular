import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import { EventForm, type VenueEvent } from "../event-form";
import { PublicationControls } from "../publication-controls";
import { EventCalendar } from "./event-calendar";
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
  const today = new Intl.DateTimeFormat("sv-SE", { timeZone: venue.timezone, year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
  const publicationLabel = { draft: "Borrador privado", scheduled: "Programado", public: "Público", hidden: "Despublicado" }[event.publication_status.state];
  return <main className="workspace-event-editor-page mx-auto">
    <Link href={`/workspace/venues/${id}/events`} className="workspace-editor-back">← Volver a eventos</Link>
    <header className="workspace-editor-header">
      <div><p className="workspace-eyebrow">PROGRAMACIÓN · DETALLE DEL EVENTO</p><h1>{event.title}<span className="workspace-title-accent">.</span></h1><p>Gestioná la ficha, las funciones y la publicación desde este espacio.</p></div>
      <div className="workspace-editor-header-actions"><span className="workspace-editor-state">{publicationLabel}</span><Link className="workspace-preview-link" href={`/venues/${id}/events/${eventId}/preview`}>Abrir vista previa ↗</Link></div>
    </header>
    <section className="workspace-event-edit-section" aria-labelledby="event-edit-title">
      <div className="workspace-editor-section-title"><div><p className="workspace-eyebrow">FICHA DEL EVENTO</p><h2 id="event-edit-title">Editar información</h2></div><span>Los cambios se guardan en esta ficha</span></div>
      <div className="workspace-editor-layout"><EventForm venueId={id} initial={event} /><div className="workspace-event-side-column"><EventCalendar performances={event.performances.map((performance) => ({ id: performance.id, starts_at_local: performance.starts_at_local, publication_state: performance.publication_status.state, availability_state: performance.availability.state }))} today={today} manageHref={`${base}/performances`} /><aside className="workspace-editor-aside workspace-publication-aside"><PublicationControls venueId={id} eventId={eventId} timezone={venue.timezone} status={event.publication_status} isActive={event.is_active ?? true} /></aside></div></div>
    </section>
  </main>;
}
