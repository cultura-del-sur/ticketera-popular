import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { Coupon } from "./actions";

export default async function CouponsPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/coupons/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a estos cupones.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar los cupones.</Alert></main>;
  const coupons = await response.json() as Coupon[];
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}`}>Volver al evento</Link><header className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-2xl font-semibold">Cupones e invitaciones</h1><Link className="rounded-md bg-primary px-4 py-3 text-primary-foreground" href={`/workspace/venues/${id}/events/${eventId}/coupons/new`}>Crear cupón</Link></header>{coupons.length === 0 ? <Alert>Todavía no hay cupones para este evento.</Alert> : <ul className="space-y-3">{coupons.map((coupon) => <li key={coupon.id}><Card className="space-y-2 p-4"><h2 className="font-semibold">{coupon.code}</h2><p>{coupon.kind === "percent" ? `${coupon.value / 100} %` : `ARS ${(coupon.value / 100).toFixed(2)}`} de descuento · {coupon.remaining_uses} usos disponibles · {coupon.is_active ? "Activo" : "Inactivo"}</p><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/coupons/${coupon.id}`}>Ver condiciones</Link></Card></li>)}</ul>}</main>;
}
