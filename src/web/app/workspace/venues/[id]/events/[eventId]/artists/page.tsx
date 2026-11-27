import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import { GrantArtistForm, RevokeArtistButton } from "./assignment-controls";

type Assignment = { id: string; event_id: string; username: string; active: boolean; granted_at: string };

export default async function ArtistAssignmentsPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/artist-access/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a estas asignaciones.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar las asignaciones. Actualizá la página para reintentar.</Alert></main>;
  const assignments = await response.json() as Assignment[];
  return <main className="mgmt-page mx-auto"><Link className="mgmt-back" href={`/workspace/venues/${id}/events/${eventId}`}>← Volver al evento</Link>
    <header className="mgmt-header"><div><p className="mgmt-eyebrow">EQUIPO · EVENTO</p><h1>Acceso de artistas<span>.</span></h1><p>Las personas asignadas pueden consultar este evento y sus ventas. No pueden modificarlo.</p></div></header>
    <div className="mgmt-two-column mgmt-artists-layout"><section className="mgmt-panel"><div className="mgmt-panel-heading"><p className="mgmt-eyebrow">NUEVO ACCESO</p><h2>Asignar una cuenta</h2><p>Buscá a la persona por su usuario de Ticketera Popular.</p></div><GrantArtistForm venueId={id} eventId={eventId} /></section>
      <section className="mgmt-panel"><div className="mgmt-panel-heading"><p className="mgmt-eyebrow">ACCESOS ACTIVOS</p><h2>Artistas con acceso</h2><p>{assignments.length} {assignments.length === 1 ? "persona asignada" : "personas asignadas"}</p></div>
      {assignments.length === 0 ? <Alert>Todavía no hay artistas asignados a este evento.</Alert> : <ul className="mgmt-assignment-list">{assignments.map((assignment) => <li key={assignment.id}><div><strong>{assignment.username}</strong><span>Asignado el {new Date(assignment.granted_at).toLocaleDateString("es-AR")}</span></div><RevokeArtistButton venueId={id} eventId={eventId} assignmentId={assignment.id} /></li>)}</ul>}</section>
    </div>
  </main>;
}
