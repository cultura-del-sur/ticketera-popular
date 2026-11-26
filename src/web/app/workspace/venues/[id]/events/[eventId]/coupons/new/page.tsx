import Link from "next/link";
import { Card } from "@/components/ui/card";
import { CouponForm } from "../coupon-form";

export default async function NewCoupon({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/coupons`}>Volver a cupones</Link><Card className="space-y-5 p-6"><h1 className="text-2xl font-semibold">Crear cupón o invitación</h1><p>Un cupón de 100 % crea una invitación sin pago. Cada entrada usa una vez el cupón.</p><CouponForm venueId={id} eventId={eventId} /></Card></main>;
}
