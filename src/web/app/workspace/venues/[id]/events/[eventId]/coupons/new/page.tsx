import Link from "next/link";
import { CouponForm } from "../coupon-form";

export default async function NewCoupon({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  return <main className="mgmt-page mx-auto"><Link className="mgmt-back" href={`/workspace/venues/${id}/events/${eventId}/coupons`}>← Volver a cupones</Link><header className="mgmt-header"><div><p className="mgmt-eyebrow">PROMOCIÓN · NUEVO</p><h1>Crear cupón<span>.</span></h1><p>Prepará un descuento o una invitación para este evento.</p></div></header><div className="mgmt-two-column"><section className="mgmt-panel" aria-label="Datos del cupón"><CouponForm venueId={id} eventId={eventId} /></section><aside className="mgmt-aside"><p className="mgmt-eyebrow">CÓMO FUNCIONA</p><h2>Una ventaja por entrada.</h2><p>Un cupón de 100 % crea una invitación sin pago. Cada entrada usa una vez el cupón, hasta agotar el máximo que definas.</p></aside></div></main>;
}
