import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import type { Coupon } from "../actions";
import { CouponForm } from "../coupon-form";

export default async function CouponPage({ params }: { params: Promise<{ id: string; eventId: string; couponId: string }> }) {
  const { id, eventId, couponId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/coupons/${encodeURIComponent(couponId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a este cupón.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el cupón.</Alert></main>;
  const coupon = await response.json() as Coupon;
  return <main className="mgmt-page mx-auto"><Link className="mgmt-back" href={`/workspace/venues/${id}/events/${eventId}/coupons`}>← Volver a cupones</Link><header className="mgmt-header"><div><p className="mgmt-eyebrow">PROMOCIÓN · EDITAR</p><h1>{coupon.code}<span>.</span></h1><p>Revisá la condición y el límite de uso antes de guardar cambios.</p></div><span className="mgmt-status">{coupon.is_active ? "Activo" : "Inactivo"}</span></header><div className="mgmt-two-column"><section className="mgmt-panel" aria-label="Datos del cupón"><CouponForm venueId={id} eventId={eventId} initial={coupon} /></section><aside className="mgmt-aside"><p className="mgmt-eyebrow">USO DEL CUPÓN</p><h2>{coupon.remaining_uses} disponibles</h2><p>Reservados: {coupon.reserved_uses}<br />Redimidos: {coupon.redeemed_uses}</p><p>Los cambios no alteran el historial de entradas ya emitidas.</p></aside></div></main>;
}
