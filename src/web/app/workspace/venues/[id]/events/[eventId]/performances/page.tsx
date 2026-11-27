import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import type { Performance } from "./actions";

export default async function PerformancesPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a estas funciones.</Alert><Link className="underline" href="/workspace">Mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar las funciones. Reintentá actualizando la página.</Alert></main>;
  const performances = await response.json() as Performance[];
  return <main className="performance-page mx-auto"><Link className="performance-back" href={`/workspace/venues/${id}/events/${eventId}`}>← Volver al evento</Link>
    <header className="performance-hero"><div><p className="performance-eyebrow">PROGRAMACIÓN</p><h1>Funciones<em>.</em></h1><p>Organizá fechas, cupos y etapas de venta para este evento.</p></div><Link className="performance-primary-link" href={`/workspace/venues/${id}/events/${eventId}/performances/new`}>Agregar función ↗</Link></header>
    {performances.length === 0 ? <Alert>Todavía no hay funciones configuradas.</Alert> : <ul className="performance-list">{performances.map((performance) => <li key={performance.id} className="performance-list-item"><div><span className="performance-eyebrow">{({ draft: "Borrador privado", scheduled: "Programada", public: "Pública", hidden: "Oculta" } as Record<string, string>)[performance.publication_status.state] ?? performance.status}</span><h2>{performance.starts_at_local.replace("T", " · ")}</h2><p>Horario local del espacio · Capacidad: {performance.capacity} · Precio base: ARS {(performance.base_price_minor / 100).toLocaleString("es-AR", { minimumFractionDigits: 2 })}</p></div><div className="performance-list-actions"><Link href={`/workspace/venues/${id}/events/${eventId}/performances/${performance.id}/stages`}>Preventa y etapas ↗</Link><Link href={`/workspace/venues/${id}/events/${eventId}/performances/${performance.id}`}>Ver y editar ↗</Link></div></li>)}</ul>}
  </main>;
}
