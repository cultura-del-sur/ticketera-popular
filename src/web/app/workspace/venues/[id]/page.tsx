import Link from "next/link";
import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet, type Venue } from "@/lib/api";

export default async function VenuePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/`);
  if (!response) redirect("/login");
  if (response.status === 403) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>Este espacio ya no está activo para tu sesión o cambió tu acceso.</Alert><Link className="underline" href="/workspace">Volver a mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No pudimos cargar el espacio. Reintentá o elegí otro espacio.</Alert><Link className="underline" href={`/workspace/venues/${encodeURIComponent(id)}`}>Reintentar</Link><Link className="block underline" href="/workspace">Volver a mis espacios</Link></main>;
  const venue = await response.json() as Venue;
  return <main className="workspace-venue-page mx-auto space-y-6"><Link className="underline" href="/workspace">← Mis espacios</Link><header><p className="workspace-eyebrow">ESPACIO ACTIVO DE ADMINISTRACIÓN</p><h1>{venue.name}<span className="workspace-title-accent">.</span></h1><p className="text-muted-foreground">Programación, cobros y entregas en un mismo lugar.</p></header><div className="workspace-action-grid"><Card className="workspace-action-card p-6"><span>01 / PROGRAMACIÓN</span><h2>Eventos</h2><p>Prepará la cartelera, las funciones y las etapas de venta.</p><Link href={`/workspace/venues/${venue.id}/events`}>Administrar eventos ↗</Link></Card><Card className="workspace-action-card p-6"><span>02 / COBROS</span><h2>Cuenta de pagos</h2><p>Revisá la configuración necesaria para comenzar a cobrar.</p><Link href={`/workspace/venues/${venue.id}/payment`}>Ver estado de cobros ↗</Link></Card><Card className="workspace-action-card p-6"><span>03 / ENTRADAS</span><h2>Entregas</h2><p>Buscá entradas emitidas y recuperá información para compradores.</p><Link href={`/workspace/venues/${venue.id}/deliveries`}>Buscar entregas ↗</Link></Card></div></main>;
}
