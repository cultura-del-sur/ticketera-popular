"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { confirmInvitation } from "@/app/venues/[id]/events/[eventId]/performances/[performanceId]/quote/confirm-invitation-action";
import { startPayment } from "@/app/venues/[id]/events/[eventId]/performances/[performanceId]/quote/start-payment-action";

export function OrderActions({ orderId, paymentRequired, paymentStatus }: {
  orderId: string; paymentRequired: boolean; paymentStatus: string;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function continueOrder() {
    setBusy(true); setError("");
    if (paymentRequired) {
      const result = await startPayment(orderId);
      if (result.ok) { window.location.assign(result.redirect_url); return; }
      setError(result.message);
    } else {
      const result = await confirmInvitation(orderId);
      if (result.ok) { router.refresh(); return; }
      setError(result.message);
    }
    setBusy(false);
  }

  if (paymentRequired && !["not_started", "retry"].includes(paymentStatus)) return null;
  return <div className="space-y-2"><Button type="button" disabled={busy} onClick={continueOrder}>{paymentRequired ? "Ir a pagar esta reserva" : "Confirmar invitación"}</Button>{error && <Alert>{error}</Alert>}</div>;
}
