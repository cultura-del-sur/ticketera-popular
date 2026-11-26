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
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href="/workspace">Volver al espacio de trabajo</Link>
    <header><h1 className="text-2xl font-semibold">Mis eventos como artista</h1><p className="text-muted-foreground">Podés consultar la configuración de los eventos que te asignaron.</p></header>
    {events.length === 0 ? <Alert>Todavía no tenés eventos asignados. Pedile acceso a la administración del espacio.</Alert> : <ul className="space-y-3">{events.map((event) => <li key={event.id}><Card className="space-y-2 p-5"><h2 className="font-semibold">{event.title}</h2><p>{event.venue.name}</p><Link className="underline" href={`/workspace/artist/events/${event.id}`}>Ver evento</Link></Card></li>)}</ul>}
  </main>;
}
