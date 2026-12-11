import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import type { VenueEvent } from "../../../event-form";
import { PerformanceForm } from "../performance-form";

export default async function NewPerformance({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a este evento.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el evento.</Alert></main>;
  const event = await response.json() as VenueEvent;
  const venueResponse = await apiGet(`/venues/${encodeURIComponent(id)}/`);
  if (!venueResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la zona horaria del espacio.</Alert></main>;
  const venue = await venueResponse.json() as { timezone: string };
  const defaultsResponse = await apiGet(`/venues/${encodeURIComponent(id)}/events/defaults/`);
  if (!defaultsResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el máximo de entradas por pedido.</Alert></main>;
  const { max_tickets_per_order: minimumCapacity } = await defaultsResponse.json() as { max_tickets_per_order: number };
  return <main className="performance-page mx-auto">
    <Link className="performance-back" href={`/workspace/venues/${id}/events/${eventId}/performances`}>← Volver a funciones</Link>
    <header className="performance-hero"><div><p className="performance-eyebrow">PROGRAMACIÓN · {event.title}</p><h1>Agregar función<em>.</em></h1><p>Elegí cuándo sucede, cuántas personas pueden asistir y el precio inicial.</p></div><span className="performance-state">Borrador privado</span></header>
    <div className="performance-layout">
      <section className="performance-panel" aria-labelledby="new-performance-title"><div className="performance-panel-heading"><span className="performance-panel-number">01</span><div><p className="performance-eyebrow">DATOS DE LA FUNCIÓN</p><h2 id="new-performance-title">Fecha y entradas</h2><p>Configurá los datos básicos para empezar.</p></div></div><PerformanceForm venueId={id} eventId={eventId} timezone={venue.timezone} defaultPrice={event.default_price} minimumCapacity={minimumCapacity} /></section>
      <aside className="performance-aside" aria-label="Próximos pasos"><p className="performance-eyebrow">DESPUÉS DE GUARDAR</p><h2>Prepará la venta.</h2><ol><li>Revisá el precio, el cupo y la apertura de venta.</li><li>Revisá el estado de venta.</li><li>Publicá esta función cuando esté lista.</li></ol><p>La función nueva no se muestra en la cartelera hasta que la publiques.</p></aside>
    </div>
  </main>;
}
