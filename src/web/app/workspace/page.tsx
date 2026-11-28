import Link from "next/link";
import { redirect } from "next/navigation";
import { selectVenue, signOut } from "@/app/actions";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { apiGet, type WorkspaceState } from "@/lib/api";
import { roleText } from "./roles";

export default async function Workspace({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const response = await apiGet("/workspace/");
  if (!response || response.status === 403) redirect("/login");
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No pudimos cargar tus espacios. Actualizá la página para reintentar.</Alert><Link className="underline" href="/workspace">Reintentar</Link></main>;
  const state = await response.json() as WorkspaceState;
  const otherVenues = state.otherVenues ?? [];
  const activeRoles = state.activeVenue ? roleText(state.activeVenue.roles) : "";
  return <main className="workspace-home mx-auto space-y-6">
    <header><div><p className="workspace-eyebrow">TU ESPACIO DE TRABAJO</p><h1>Mis espacios<br /><em>culturales.</em></h1><p>Gestioná la programación, la venta y el ingreso desde el espacio que tenés asignado.</p></div><form action={signOut} className="workspace-logout"><Button type="submit" variant="outline" className="min-h-11">Salir</Button></form></header>
    {state.accessLost && <Alert>Perdiste acceso al espacio activo. Elegí otro de tus espacios disponibles.</Alert>}
    {error === "access" && <Alert>No pudimos seleccionar ese espacio. Puede que tu acceso haya cambiado. Elegí uno de los espacios disponibles.</Alert>}
    {error === "unavailable" && <Alert>No pudimos guardar la selección. <Link className="underline" href="/workspace">Reintentá</Link>.</Alert>}
    {state.activeVenue && <p role="status" className="workspace-active">Espacio activo: <strong>{state.activeVenue.name}</strong>{activeRoles && <> · Tu rol: {activeRoles}</>}</p>}
    <nav aria-label="Otras áreas de trabajo" className="workspace-role-nav"><Link href="/workspace/artist">✳ &nbsp; Mis eventos como artista</Link><Link href="/workspace/door">↗ &nbsp; Mis funciones de puerta</Link></nav>
    {state.venues.length === 0 ? <Alert>No tenés espacios para administrar. Si te asignaron como artista o personal de puerta, usá los enlaces de arriba{otherVenues.length > 0 && " o los espacios de abajo"}. <Link className="underline" href="/workspace/access-help">Cómo solicitar acceso de administración</Link>.</Alert> :
      <section><div className="workspace-section-head"><h2>Administrar espacios</h2><span>{state.venues.length} {state.venues.length === 1 ? "ESPACIO ASIGNADO" : "ESPACIOS ASIGNADOS"}</span></div><ul className="grid gap-4 sm:grid-cols-2">{state.venues.map((venue) => {
        const active = state.activeVenue?.id === venue.id;
        return <li key={venue.id}><div className="workspace-venue-card space-y-4"><h3>{venue.name}</h3>{roleText(venue.roles) && <p className="workspace-venue-role">Tu rol: <strong>{roleText(venue.roles)}</strong></p>}<p>{active ? "Espacio activo" : "Disponible para seleccionar"}</p>
          {active ? <Link href={`/workspace/venues/${venue.id}`}>Abrir {venue.name} ↗</Link> :
            <form action={selectVenue}><input type="hidden" name="venueId" value={venue.id} /><Button type="submit" className="min-h-11">Seleccionar {venue.name}</Button></form>}
        </div></li>;
      })}</ul></section>}
    {otherVenues.length > 0 && <section><div className="workspace-section-head"><h2>Otros espacios donde trabajás</h2><span>{otherVenues.length} {otherVenues.length === 1 ? "ESPACIO" : "ESPACIOS"}</span></div><ul className="grid gap-4 sm:grid-cols-2">{otherVenues.map((venue) =>
      <li key={venue.id}><div className="workspace-venue-card space-y-4"><h3>{venue.name}</h3><p className="workspace-venue-role">Tu rol: <strong>{roleText(venue.roles)}</strong></p>
        <div className="workspace-venue-links">{venue.roles.includes("artist") && <Link href="/workspace/artist">Mis eventos como artista ↗</Link>}{venue.roles.includes("door") && <Link href="/workspace/door">Mis funciones de puerta ↗</Link>}</div>
      </div></li>)}</ul></section>}
  </main>;
}
