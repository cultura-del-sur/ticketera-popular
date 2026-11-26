import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { publicApiGet } from "@/lib/api";

type PublicPerformance = { id: string; starts_at_local: string; venue_timezone: string; availability: { state: string; price_minor: number | null; next_opens_at: string | null } };
type PublicEvent = { title: string; description: string; performances: PublicPerformance[] };

export default async function PublicEventPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="mx-auto max-w-3xl p-6"><Alert>Este evento no está disponible.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el evento. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as PublicEvent;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><h1 className="text-3xl font-semibold">{event.title}</h1><p className="whitespace-pre-wrap">{event.description}</p>
    <section className="space-y-3"><h2 className="text-xl font-semibold">Funciones</h2>{event.performances.length === 0 ? <Alert>No hay funciones públicas.</Alert> : <ul className="space-y-3">{event.performances.map((performance) => <li key={performance.id}><Card className="space-y-2 p-4"><h3 className="font-semibold">{performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone})</h3><p>{performance.availability.state === "not_yet_open" ? "Venta aún no abierta" : performance.availability.state === "paused" ? "Venta pausada" : performance.availability.state === "available" ? "Entradas disponibles" : "Entradas no disponibles"}</p>{performance.availability.state === "available" && performance.availability.price_minor !== null && <p>Precio base: ARS {(performance.availability.price_minor / 100).toFixed(2)}</p>}{performance.availability.next_opens_at && <p>Próxima apertura: {new Date(performance.availability.next_opens_at).toLocaleString("es-AR", { timeZone: performance.venue_timezone })}</p>}</Card></li>)}</ul>}</section>
  </main>;
}
