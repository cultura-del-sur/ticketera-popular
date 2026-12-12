import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import type { Performance } from "../actions";
import { PerformanceForm } from "../performance-form";
import { PublicationControls } from "../../../publication-controls";
import { assignDoorWorker, revokeDoorWorker } from "./door-actions";

type DoorAssignment = { id: string; user_id: number; username: string };

export default async function PerformancePage({ params, searchParams }: { params: Promise<{ id: string; eventId: string; performanceId: string }>; searchParams: Promise<{ door_error?: string; door_saved?: string }> }) {
  const { id, eventId, performanceId } = await params;
  const { door_error, door_saved } = await searchParams;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a esta función.</Alert><Link className="underline" href="/workspace">Mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la función.</Alert></main>;
  const performance = await response.json() as Performance;
  const defaultsResponse = await apiGet(`/venues/${encodeURIComponent(id)}/events/defaults/`);
  if (!defaultsResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el máximo de entradas por pedido.</Alert></main>;
  const { max_tickets_per_order: minimumCapacity } = await defaultsResponse.json() as { max_tickets_per_order: number };
  const assignmentsResponse = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/door-assignments/`);
  const assignments = assignmentsResponse?.ok ? await assignmentsResponse.json() as DoorAssignment[] : null;
  const base = `/workspace/venues/${id}/events/${eventId}/performances/${performanceId}`;
  const publicationLabel = { draft: "Borrador privado", scheduled: "Programada", public: "Pública", hidden: "Despublicada" }[performance.publication_status.state];
  return <main className="performance-page mx-auto">
    <Link className="performance-back" href={`/workspace/venues/${id}/events/${eventId}/performances`}>← Volver a funciones</Link>
    <header className="performance-hero"><div><p className="performance-eyebrow">PROGRAMACIÓN · DETALLE DE FUNCIÓN</p><h1>Editar función<em>.</em></h1><p>{performance.starts_at_local.replace("T", " · ")} · horario local del espacio</p></div><span className="performance-state">{publicationLabel}</span></header>
    <section className="performance-actions" aria-labelledby="performance-actions-title"><div className="performance-section-heading"><p className="performance-eyebrow">HERRAMIENTAS</p><h2 id="performance-actions-title">Gestionar función</h2><p>Prepará la venta y las tareas de puerta.</p></div><div className="performance-action-grid">
      <Link href={`${base}/paper`}><span>02 · PUERTA</span><strong>Lista en papel</strong><small>Cierre online y preparación de la lista</small><b aria-hidden="true">↗</b></Link>
      <Link href={`${base}/offline-cash`}><span>03 · REGISTRO</span><strong>Efectivo offline</strong><small>Registrar cobros fuera de línea</small><b aria-hidden="true">↗</b></Link>
    </div></section>
    <section className="performance-edit-section" aria-labelledby="performance-edit-title"><div className="performance-section-heading"><p className="performance-eyebrow">FICHA DE LA FUNCIÓN</p><h2 id="performance-edit-title">Fecha y entradas</h2><p>Actualizá la información y decidí cuándo hacerla pública.</p></div><div className="performance-layout">
      <div className="performance-panel"><div className="performance-panel-heading"><span className="performance-panel-number">01</span><div><p className="performance-eyebrow">DATOS BÁSICOS</p><h2>Editar datos</h2><p>Fecha, capacidad y precio inicial.</p></div></div><PerformanceForm venueId={id} eventId={eventId} timezone={performance.venue_timezone} defaultPrice={null} minimumCapacity={minimumCapacity} initial={performance} /></div>
      <aside className="performance-aside" aria-label="Estado de publicación"><PublicationControls venueId={id} eventId={eventId} performanceId={performanceId} timezone={performance.venue_timezone} status={performance.publication_status} /></aside>
    </div></section>
    <section className="performance-door" aria-labelledby="performance-door-title"><div className="performance-section-heading"><p className="performance-eyebrow">EQUIPO</p><h2 id="performance-door-title">Personal de puerta</h2><p>Asigná una cuenta a esta función para que aparezca en su espacio de trabajo de puerta.</p></div>{door_error && <Alert>No pudimos actualizar el acceso. Revisá el nombre de usuario y reintentá.</Alert>}{door_saved && <Alert>Acceso de puerta actualizado.</Alert>}{assignments === null ? <Alert>No pudimos cargar las asignaciones.</Alert> : <><form action={assignDoorWorker.bind(null, id, eventId, performanceId)} className="door-assignment-form"><label>Usuario de la persona<input name="username" required /></label><button className="bg-primary text-primary-foreground" type="submit">Asignar a puerta</button></form>{assignments.length === 0 ? <p>No hay personas asignadas.</p> : <ul className="performance-assignment-list">{assignments.map((assignment) => <li key={assignment.id}><span>{assignment.username}</span><form action={revokeDoorWorker.bind(null, id, eventId, performanceId, assignment.user_id)}><button type="submit">Revocar acceso</button></form></li>)}</ul>}</>}</section>
  </main>;
}
