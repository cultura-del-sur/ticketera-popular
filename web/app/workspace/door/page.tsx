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
  return <main className="mx-auto max-w-3xl space-y-5 p-6"><Link className="underline" href="/workspace">Volver a mi trabajo</Link><h1 className="text-2xl font-semibold">Mis funciones de puerta</h1>{performances.length === 0 ? <Alert>No tenés funciones de puerta asignadas.</Alert> : <ul className="grid gap-4">{performances.map((performance) => <li key={performance.id}><Card className="space-y-2 p-5"><h2 className="text-lg font-semibold">{performance.event_title}</h2><p>{performance.venue.name}</p><p>Inicio local: {localTime(performance.starts_at_local)} ({performance.venue.timezone})</p><Link className="font-medium underline" href={`/workspace/door/${performance.id}`}>Abrir puerta</Link></Card></li>)}</ul>}</main>;
}
