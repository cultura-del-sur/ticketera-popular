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
  return <main className="workspace-events-page mx-auto space-y-6">
    <Link href={`/workspace/venues/${id}`} className="underline">← Volver al espacio</Link>
    <header className="flex flex-wrap items-end justify-between gap-5"><div><p className="workspace-eyebrow">PROGRAMACIÓN</p><h1>Eventos<span className="workspace-title-accent">.</span></h1><p>Organizá lo que sucede en tu espacio.</p></div><Link className="workspace-create-link" href={`/workspace/venues/${id}/events/new`}>Crear evento ↗</Link></header>
    {events.length === 0 ? <Alert>Todavía no hay eventos en este espacio.</Alert> : <ul className="workspace-event-list">{events.map((event, index) => <li key={event.id}><Card className="workspace-event-card"><span className="workspace-event-index">{String(index + 1).padStart(2, "0")}</span><div><span className="workspace-event-status">{event.is_active ? "Activo" : "Desactivado"} · {event.status === "draft" ? "Borrador privado" : event.status}</span><h2>{event.title}</h2></div><Link href={`/workspace/venues/${id}/events/${event.id}`}>Ver y editar ↗</Link></Card></li>)}</ul>}
  </main>;
}
