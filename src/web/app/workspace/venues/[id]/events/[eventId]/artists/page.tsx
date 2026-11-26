import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { GrantArtistForm, RevokeArtistButton } from "./assignment-controls";

type Assignment = { id: string; event_id: string; username: string; active: boolean; granted_at: string };

export default async function ArtistAssignmentsPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/artist-access/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a estas asignaciones.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar las asignaciones. Actualizá la página para reintentar.</Alert></main>;
  const assignments = await response.json() as Assignment[];
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}`}>Volver al evento</Link>
    <header><h1 className="text-2xl font-semibold">Acceso de artistas</h1><p className="text-muted-foreground">Cada artista asignado puede consultar este evento. No puede modificarlo.</p></header>
    <Card className="p-6"><GrantArtistForm venueId={id} eventId={eventId} /></Card>
    <section className="space-y-3"><h2 className="text-lg font-semibold">Artistas con acceso</h2>
      {assignments.length === 0 ? <Alert>Todavía no hay artistas asignados a este evento.</Alert> : <ul className="space-y-3">{assignments.map((assignment) => <li key={assignment.id}><Card className="flex flex-wrap items-center justify-between gap-4 p-4"><div><p className="font-medium">{assignment.username}</p><p className="text-sm text-muted-foreground">Asignado el {new Date(assignment.granted_at).toLocaleDateString("es-AR")}</p></div><RevokeArtistButton venueId={id} eventId={eventId} assignmentId={assignment.id} /></Card></li>)}</ul>}
    </section>
  </main>;
}
