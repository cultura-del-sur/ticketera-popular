import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import { DecisionControls } from "./decision-controls";
import type { CaseStatus } from "./actions";

export default async function PendingBuyerPage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string; orderId: string }> }) {
  const { id, eventId, performanceId, orderId } = await params;
  const base = `/workspace/venues/${id}/events/${eventId}/performances/${performanceId}/paper`;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/paper/pending/${encodeURIComponent(orderId)}/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>Solo la administración del espacio puede registrar una decisión para un pago pendiente. Pedí ayuda a una persona administradora en la puerta.</Alert><Link className="underline" href="/workspace/door">Volver a mis funciones de puerta</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No encontramos este caso en la lista de papel.</Alert><Link className="underline" href={base}>Volver al control en papel</Link></main>;
  const state = await response.json() as CaseStatus;
  return <main className="workspace-ops-page mx-auto space-y-6"><Link className="underline" href={base}>Volver al control en papel</Link><header><h1 className="text-2xl font-semibold">Decisión de puerta · {state.buyer_name}</h1><p>Pedido {state.order_id} · {state.quantity} entrada{state.quantity === 1 ? "" : "s"}</p></header><DecisionControls venueId={id} eventId={eventId} performanceId={performanceId} orderId={orderId} initial={state} /></main>;
}
