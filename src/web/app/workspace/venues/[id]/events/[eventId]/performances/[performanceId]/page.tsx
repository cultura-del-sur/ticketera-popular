import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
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
  const assignmentsResponse = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/door-assignments/`);
  const assignments = assignmentsResponse?.ok ? await assignmentsResponse.json() as DoorAssignment[] : null;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/performances`}>Volver a funciones</Link><Card className="space-y-5 p-6"><h1 className="text-2xl font-semibold">Editar función</h1><PublicationControls venueId={id} eventId={eventId} performanceId={performanceId} timezone={performance.venue_timezone} status={performance.publication_status} /><Link className="font-medium underline" href={`/workspace/venues/${id}/events/${eventId}/performances/${performanceId}/stages`}>Configurar etapas de venta</Link><Link className="font-medium underline" href={`/workspace/venues/${id}/events/${eventId}/performances/${performanceId}/paper`}>Cerrar venta online y preparar lista en papel</Link><Link className="font-medium underline" href={`/workspace/venues/${id}/events/${eventId}/performances/${performanceId}/offline-cash`}>Registrar efectivo cobrado offline</Link><PerformanceForm venueId={id} eventId={eventId} timezone={performance.venue_timezone} defaultPrice={null} initial={performance} /></Card><Card className="space-y-4 p-6"><h2 className="text-xl font-semibold">Personal de puerta</h2><p>Asigná una cuenta a esta función para que aparezca en su espacio de trabajo de puerta.</p>{door_error && <Alert>No pudimos actualizar el acceso. Revisá el nombre de usuario y reintentá.</Alert>}{door_saved && <Alert>Acceso de puerta actualizado.</Alert>}{assignments === null ? <Alert>No pudimos cargar las asignaciones.</Alert> : <><form action={assignDoorWorker.bind(null, id, eventId, performanceId)} className="flex flex-wrap items-end gap-3"><label className="block">Usuario de la persona<input name="username" required className="mt-1 block rounded-md border px-3 py-2" /></label><button className="rounded-md bg-primary px-4 py-2 text-primary-foreground" type="submit">Asignar a puerta</button></form>{assignments.length === 0 ? <p>No hay personas asignadas.</p> : <ul className="space-y-2">{assignments.map((assignment) => <li key={assignment.id} className="flex items-center justify-between gap-3 rounded-md border p-3"><span>{assignment.username}</span><form action={revokeDoorWorker.bind(null, id, eventId, performanceId, assignment.user_id)}><button className="underline" type="submit">Revocar acceso</button></form></li>)}</ul>}</>}</Card></main>;
}
