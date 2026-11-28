import { money } from "@/lib/money";
import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";

type ArtistEventDetail = {
  id: string; title: string; description: string; status: string; fee_kind: string; fee_value: string | number;
  default_price: string | null; max_tickets_per_order: number;
  venue: { id: string; name: string; timezone: string }; artists: { name: string }[];
  performances: { id: string; starts_at_local: string; venue_timezone: string; capacity: number; base_price: string; status: string; stages: { id: string; opens_at_local: string; price: string; allocation: number }[] }[];
  coupons: { id: string; code: string; kind: string; value: string | number; remaining_uses: number; is_active: boolean }[];
};


export default async function ArtistEventPage({ params }: { params: Promise<{ eventId: string }> }) {
  const { eventId } = await params;
  const response = await apiGet(`/artists/events/${encodeURIComponent(eventId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No tenés acceso a este evento o la asignación ya no está activa.</Alert><Link className="underline" href="/workspace/artist">Volver a mis eventos</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar este evento. Actualizá la página para reintentar.</Alert></main>;
  const event = await response.json() as ArtistEventDetail;
  return <main className="workspace-ops-page mx-auto space-y-6"><Link className="underline" href="/workspace/artist">Volver a mis eventos</Link>
    <header><p className="text-sm font-medium">Vista de solo lectura · {event.venue.name}</p><h1 className="text-2xl font-semibold">{event.title}</h1><p>Estado: {event.status}</p></header>
    <Link className="inline-block font-medium underline" href={`/workspace/artist/events/${eventId}/sales`}>Ver ventas de entradas</Link>
    <Card className="space-y-3 p-5"><h2 className="text-lg font-semibold">Configuración del evento</h2><p className="whitespace-pre-wrap">{event.description}</p><p>Artistas: {event.artists.map((artist) => artist.name).join(", ") || "Sin artistas cargados"}</p><p>Precio predeterminado: {event.default_price === null ? "Sin definir" : money(event.default_price)}</p><p>Máximo por compra: {event.max_tickets_per_order}</p><p>Tarifa: {event.fee_kind === "fixed" ? money(String(event.fee_value)) : `${Number(event.fee_value) / 100} %`}</p></Card>
    <section className="space-y-3"><h2 className="text-lg font-semibold">Funciones y etapas de venta</h2>{event.performances.length === 0 ? <Alert>Todavía no hay funciones configuradas.</Alert> : <ul className="space-y-3">{event.performances.map((performance) => <li key={performance.id}><Card className="space-y-2 p-5"><h3 className="font-semibold">{performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone})</h3><p>Estado: {performance.status} · Capacidad: {performance.capacity} · Precio base: {money(performance.base_price)}</p>{performance.stages.length === 0 ? <p>Sin etapas de venta.</p> : <ul className="list-disc pl-5">{performance.stages.map((stage) => <li key={stage.id}>Abre {stage.opens_at_local.replace("T", " ")} · {money(stage.price)} · Cupo {stage.allocation}</li>)}</ul>}</Card></li>)}</ul>}</section>
    <section className="space-y-3"><h2 className="text-lg font-semibold">Cupones e invitaciones</h2>{event.coupons.length === 0 ? <Alert>Todavía no hay cupones configurados.</Alert> : <ul className="space-y-3">{event.coupons.map((coupon) => <li key={coupon.id}><Card className="p-4"><p className="font-medium">{coupon.code}</p><p>{coupon.kind === "percent" ? `${Number(coupon.value) / 100} %` : money(String(coupon.value))} · {coupon.remaining_uses} usos disponibles · {coupon.is_active ? "Activo" : "Inactivo"}</p></Card></li>)}</ul>}</section>
  </main>;
}
