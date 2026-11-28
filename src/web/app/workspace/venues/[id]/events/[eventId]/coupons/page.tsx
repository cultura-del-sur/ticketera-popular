import { money } from "@/lib/money";
import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import type { Coupon } from "./actions";

export default async function CouponsPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/coupons/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a estos cupones.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar los cupones.</Alert></main>;
  const coupons = await response.json() as Coupon[];
  return <main className="mgmt-page mx-auto"><Link className="mgmt-back" href={`/workspace/venues/${id}/events/${eventId}`}>← Volver al evento</Link><header className="mgmt-header"><div><p className="mgmt-eyebrow">PROMOCIÓN · EVENTO</p><h1>Cupones e invitaciones<span>.</span></h1><p>Administrá descuentos y entradas de cortesía para este evento.</p></div><Link className="mgmt-primary-link" href={`/workspace/venues/${id}/events/${eventId}/coupons/new`}>Crear cupón ↗</Link></header>{coupons.length === 0 ? <Alert>Todavía no hay cupones para este evento.</Alert> : <section aria-label="Cupones del evento"><div className="mgmt-section-title"><h2>Cupones configurados</h2><span>{coupons.length} en total</span></div><ul className="mgmt-list">{coupons.map((coupon) => <li key={coupon.id} className="mgmt-list-row"><div><span className="mgmt-eyebrow">{coupon.is_active ? "ACTIVO" : "INACTIVO"}</span><h3>{coupon.code}</h3><p>{coupon.kind === "percent" ? `${Number(coupon.value) / 100} %` : money(String(coupon.value))} de descuento · {coupon.remaining_uses} usos disponibles</p></div><Link href={`/workspace/venues/${id}/events/${eventId}/coupons/${coupon.id}`}>Ver condiciones ↗</Link></li>)}</ul></section>}</main>;
}
