import Link from "next/link";
import { redirect } from "next/navigation";
import { signOut } from "@/app/actions";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { apiGet, type Venue } from "@/lib/api";

export default async function Workspace() {
  const response = await apiGet("/venues/");
  if (!response || response.status === 403) redirect("/login");
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar tus espacios. Actualizá la página para reintentar.</Alert></main>;
  const venues = await response.json() as Venue[];
  return <main className="mx-auto max-w-3xl space-y-6 p-6">
    <header className="flex items-center justify-between gap-4"><div><h1 className="text-2xl font-semibold">Mis espacios</h1><p className="text-muted-foreground">Administración de espacios asignados</p></div><form action={signOut}><Button type="submit" className="min-h-11">Salir</Button></form></header>
    {venues.length === 0 ? <Alert>No tenés espacios asignados. Pedile acceso a una persona administradora de la plataforma.</Alert> :
      <ul className="grid gap-4 sm:grid-cols-2">{venues.map((venue) => <li key={venue.id}><Card className="space-y-3 p-6"><h2 className="text-lg font-semibold">{venue.name}</h2><Link className="font-medium underline underline-offset-4" href={`/workspace/venues/${venue.id}`}>Entrar al espacio</Link></Card></li>)}</ul>}
  </main>;
}
