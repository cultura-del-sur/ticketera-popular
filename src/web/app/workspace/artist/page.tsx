import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";

type ArtistEvent = { id: string; title: string; venue: { id: string; name: string } };

export default async function ArtistWorkspacePage() {
  const response = await apiGet("/artists/events/");
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>Iniciá sesión para ver tus eventos asignados.</Alert><Link className="underline" href="/login">Ingresar</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar tus eventos. Actualizá la página para reintentar.</Alert></main>;
  const events = await response.json() as ArtistEvent[];
  return <main className="workspace-list-page mx-auto space-y-6"><Link className="underline" href="/workspace">← Volver al espacio de trabajo</Link>
    <header><p className="workspace-eyebrow">MIRADA ARTISTA</p><h1>Mis eventos<br /><em>como artista.</em></h1><p className="text-muted-foreground">Consultá tus eventos y los números que compartís con el espacio.</p></header>
    {events.length === 0 ? <Alert>Todavía no tenés eventos asignados. Pedile acceso a la administración del espacio.</Alert> : <ul className="grid gap-4 sm:grid-cols-2">{events.map((event) => <li key={event.id}><Card className="workspace-simple-card space-y-3 p-6"><span className="workspace-event-status">{event.venue.name}</span><h2>{event.title}</h2><Link href={`/workspace/artist/events/${event.id}`}>Ver evento ↗</Link></Card></li>)}</ul>}
  </main>;
}
