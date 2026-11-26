import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { VenueEvent } from "./event-form";

export default async function EventsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a estos eventos.</Alert><Link href="/workspace" className="underline">Mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar los eventos. Reintentá actualizando la página.</Alert></main>;
  const events = await response.json() as VenueEvent[];
  return <main className="mx-auto max-w-3xl space-y-6 p-6">
    <Link href={`/workspace/venues/${id}`} className="underline">Volver al espacio</Link>
    <header className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-2xl font-semibold">Eventos</h1><Link className="rounded-md bg-primary px-4 py-3 text-primary-foreground" href={`/workspace/venues/${id}/events/new`}>Crear evento</Link></header>
    {events.length === 0 ? <Alert>Todavía no hay eventos en este espacio.</Alert> : <ul className="space-y-3">{events.map((event) => <li key={event.id}><Card className="p-4"><h2 className="font-semibold">{event.title}</h2><p className="text-sm">{event.is_active ? "Activo" : "Desactivado"} · {event.status === "draft" ? "Borrador privado" : event.status}</p><Link className="underline" href={`/workspace/venues/${id}/events/${event.id}`}>Ver y editar</Link></Card></li>)}</ul>}
  </main>;
}
