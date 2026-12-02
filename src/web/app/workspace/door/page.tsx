import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";

type DoorPerformance = { id: string; event_title: string; venue: { id: string; name: string; timezone: string }; starts_at_local: string };

function localTime(value: string) {
  const [date, time] = value.split("T");
  return `${date} ${time}`;
}

export default async function DoorWorkspace() {
  const response = await apiGet("/door/performances/");
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>Iniciá sesión para ver tus funciones de puerta.</Alert><Link className="underline" href="/login">Ingresar</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar tus funciones de puerta. Actualizá la página para reintentar.</Alert></main>;
  const performances = await response.json() as DoorPerformance[];
  return <main className="workspace-list-page mx-auto space-y-5"><Link className="underline" href="/workspace">← Volver a mi trabajo</Link><header><p className="workspace-eyebrow">INGRESO</p><h1>Mis funciones<br /><em>de puerta.</em></h1><p>Elegí la función que vas a controlar.</p></header>{performances.length === 0 ? <Alert>No tenés funciones de puerta asignadas.</Alert> : <ul className="grid gap-4">{performances.map((performance) => <li key={performance.id}><Card className="workspace-simple-card space-y-3 p-6"><span className="workspace-event-status">{performance.venue.name}</span><h2>{performance.event_title}</h2><p>Inicio local: {localTime(performance.starts_at_local)} ({performance.venue.timezone})</p><Link href={`/workspace/door/${performance.id}`}>Abrir puerta ↗</Link></Card></li>)}</ul>}</main>;
}
