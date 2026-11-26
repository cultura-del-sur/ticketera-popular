import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import type { Coupon } from "../actions";
import { CouponForm } from "../coupon-form";

export default async function CouponPage({ params }: { params: Promise<{ id: string; eventId: string; couponId: string }> }) {
  const { id, eventId, couponId } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/coupons/${encodeURIComponent(couponId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a este cupón.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el cupón.</Alert></main>;
  const coupon = await response.json() as Coupon;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/coupons`}>Volver a cupones</Link><Card className="space-y-5 p-6"><h1 className="text-2xl font-semibold">Cupón {coupon.code}</h1><CouponForm venueId={id} eventId={eventId} initial={coupon} /></Card></main>;
}
