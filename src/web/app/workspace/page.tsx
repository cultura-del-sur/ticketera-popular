import Link from "next/link";
import { redirect } from "next/navigation";
import { selectVenue, signOut } from "@/app/actions";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { apiGet, type WorkspaceState } from "@/lib/api";

export default async function Workspace({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const response = await apiGet("/workspace/");
  if (!response || response.status === 403) redirect("/login");
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No pudimos cargar tus espacios. Actualizá la página para reintentar.</Alert><Link className="underline" href="/workspace">Reintentar</Link></main>;
  const state = await response.json() as WorkspaceState;
  return <main className="mx-auto max-w-3xl space-y-6 p-6">
    <header className="flex items-center justify-between gap-4"><div><h1 className="text-2xl font-semibold">Mis espacios</h1><p className="text-muted-foreground">Administración de espacios asignados</p></div><form action={signOut}><Button type="submit" className="min-h-11">Salir</Button></form></header>
    {state.accessLost && <Alert>Perdiste acceso al espacio activo. Elegí otro de tus espacios disponibles.</Alert>}
    {error === "access" && <Alert>No pudimos seleccionar ese espacio. Puede que tu acceso haya cambiado. Elegí uno de los espacios disponibles.</Alert>}
    {error === "unavailable" && <Alert>No pudimos guardar la selección. <Link className="underline" href="/workspace">Reintentá</Link>.</Alert>}
    {state.activeVenue && <p role="status" className="font-medium">Espacio activo: {state.activeVenue.name}</p>}
    <nav aria-label="Otras áreas de trabajo" className="flex flex-wrap gap-5"><Link className="font-medium underline" href="/workspace/artist">Mis eventos como artista</Link><Link className="font-medium underline" href="/workspace/door">Mis funciones de puerta</Link></nav>
    {state.venues.length === 0 ? <Alert>No tenés espacios para administrar. Si te asignaron como artista o personal de puerta, usá los enlaces de arriba. <Link className="underline" href="/workspace/access-help">Cómo solicitar acceso de administración</Link>.</Alert> :
      <ul className="grid gap-4 sm:grid-cols-2">{state.venues.map((venue) => {
        const active = state.activeVenue?.id === venue.id;
        return <li key={venue.id}><Card className="space-y-3 p-6"><h2 className="text-lg font-semibold">{venue.name}</h2><p className="text-sm">{active ? "Espacio activo" : "Disponible para seleccionar"}</p>
          {active ? <Link className="inline-block font-medium underline underline-offset-4" href={`/workspace/venues/${venue.id}`}>Abrir {venue.name}</Link> :
            <form action={selectVenue}><input type="hidden" name="venueId" value={venue.id} /><Button type="submit" className="min-h-11">Seleccionar {venue.name}</Button></form>}
        </Card></li>;
      })}</ul>}
  </main>;
}
