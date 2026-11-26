import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";

type DoorPerformance = { id: string; event_title: string; venue: { name: string; timezone: string }; starts_at_local: string };

export default async function DoorPerformancePage({ params }: { params: Promise<{ performanceId: string }> }) {
  const { performanceId } = await params;
  const response = await apiGet(`/door/performances/${encodeURIComponent(performanceId)}/`);
  if (!response || response.status === 403 || response.status === 404) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No tenés acceso a esta función de puerta o tu asignación fue revocada.</Alert><Link className="underline" href="/workspace/door">Volver a mis funciones de puerta</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No pudimos cargar la función de puerta.</Alert><Link className="underline" href="/workspace/door">Volver a mis funciones de puerta</Link></main>;
  const performance = await response.json() as DoorPerformance;
  return <main className="mx-auto max-w-3xl space-y-5 p-6"><Link className="underline" href="/workspace/door">Volver a mis funciones de puerta</Link><Card className="space-y-3 p-6"><h1 className="text-2xl font-semibold">Puerta · {performance.event_title}</h1><p>Espacio: {performance.venue.name}</p><p>Inicio local: {performance.starts_at_local.replace("T", " ")} ({performance.venue.timezone})</p><Alert>La validación de entradas y las ventas en puerta se habilitarán en las próximas historias.</Alert></Card></main>;
}
