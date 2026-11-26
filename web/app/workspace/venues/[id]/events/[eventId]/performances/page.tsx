import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { Performance } from "./actions";

export default async function PerformancesPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a estas funciones.</Alert><Link className="underline" href="/workspace">Mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar las funciones. Reintentá actualizando la página.</Alert></main>;
  const performances = await response.json() as Performance[];
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}`}>Volver al evento</Link>
    <header className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-2xl font-semibold">Funciones</h1><Link className="rounded-md bg-primary px-4 py-3 text-primary-foreground" href={`/workspace/venues/${id}/events/${eventId}/performances/new`}>Agregar función</Link></header>
    {performances.length === 0 ? <Alert>Todavía no hay funciones configuradas.</Alert> : <ul className="space-y-3">{performances.map((performance) => <li key={performance.id}><Card className="space-y-2 p-4"><h2 className="font-semibold">{performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone})</h2><p>Capacidad: {performance.capacity} · Precio base: ARS {(performance.base_price_minor / 100).toFixed(2)} · Borrador privado</p><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/performances/${performance.id}`}>Ver y editar</Link></Card></li>)}</ul>}
  </main>;
}
