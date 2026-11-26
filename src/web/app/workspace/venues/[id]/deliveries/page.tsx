import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { apiGet } from "@/lib/api";
import { retryDelivery } from "./actions";

type Delivery = { id: string; kind: string; recipient: string; state: string;
  attempts: number; next_attempt_at: string | null; sent_at: string | null; last_error_class: string | null };
type DeliveryStatus = { order_id: string; buyer_email: string; order_status: string;
  tickets: { id: string; human_code: string; status: string }[]; notifications: Delivery[] };

const stateLabel: Record<string, string> = {
  pending: "Pendiente", sending: "Enviando", failed: "Falló", sent: "Enviado",
  held_for_policy: "Retenido hasta aprobar destinatarios",
};
const kindLabel: Record<string, string> = {
  buyer_confirmation: "Confirmación al comprador", venue_sale: "Aviso al espacio",
  artist_sale: "Aviso a artista",
};

export default async function DeliveriesPage({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ order_id?: string; retried?: string; error?: string }>;
}) {
  const { id } = await params;
  const query = await searchParams;
  const orderId = query.order_id?.trim() ?? "";
  let status: DeliveryStatus | null = null;
  let notFound = false;
  let accessDenied = false;
  let loadError = false;
  if (orderId) {
    const response = await apiGet(`/venues/${encodeURIComponent(id)}/orders/${encodeURIComponent(orderId)}/delivery/`);
    if (!response || response.status === 403) accessDenied = true;
    else if (response.status === 404) notFound = true;
    else if (response.ok) status = await response.json() as DeliveryStatus;
    else loadError = true;
  }
  return <main className="mx-auto max-w-4xl space-y-6 p-6">
    <Link className="underline" href={`/workspace/venues/${id}`}>Volver al espacio</Link>
    <Card className="space-y-4 p-6"><h1 className="text-2xl font-semibold">Entregas de entradas</h1>
      <p>Buscá por la referencia del pedido para revisar el envío o ayudar a recuperar entradas ya emitidas.</p>
      <form method="get" className="flex flex-wrap gap-2"><label className="min-w-64 flex-1">Referencia del pedido<input required name="order_id" defaultValue={orderId} className="mt-1 w-full rounded-md border px-3 py-2" /></label><Button type="submit" className="self-end">Buscar pedido</Button></form>
      {query.retried && <Alert>El aviso se reencoló. El worker volverá a intentar el envío.</Alert>}
      {query.error && <Alert>No pudimos reencolar el aviso. Revisá el estado y reintentá.</Alert>}
      {accessDenied && <Alert>No tenés acceso a este pedido del espacio activo.</Alert>}
      {notFound && <Alert>No encontramos un pedido con esa referencia en este espacio.</Alert>}
      {loadError && <Alert>No pudimos consultar la entrega. Actualizá la página para reintentar.</Alert>}
    </Card>
    {status && <Card className="space-y-5 p-6"><h2 className="text-xl font-semibold">Pedido {status.order_id}</h2><p>Comprador: {status.buyer_email}</p><p>Estado del pedido: {status.order_status === "issued" ? "Entradas emitidas" : status.order_status}</p>
      {status.tickets.length > 0 && <section className="space-y-2"><h3 className="font-semibold">Entradas existentes</h3><ul>{status.tickets.map((ticket) => <li key={ticket.id}>Código {ticket.human_code} · {ticket.status === "valid" ? "Válida" : ticket.status}</li>)}</ul></section>}
      <section className="space-y-3"><h3 className="font-semibold">Avisos</h3>{status.notifications.length === 0 && <p>No hay avisos registrados.</p>}{status.notifications.map((item) => <div key={item.id} className="space-y-1 rounded-md border p-3"><p className="font-medium">{kindLabel[item.kind] ?? item.kind} · {stateLabel[item.state] ?? item.state}</p><p>Destinatario: {item.recipient}</p><p>Intentos: {item.attempts}</p>{item.sent_at && <p>Enviado: {new Date(item.sent_at).toLocaleString("es-AR")}</p>}{item.next_attempt_at && <p>Próximo intento: {new Date(item.next_attempt_at).toLocaleString("es-AR")}</p>}{item.last_error_class && <p>Último error: {item.last_error_class}</p>}{item.kind === "buyer_confirmation" && item.state === "failed" && <form action={retryDelivery.bind(null, id, status.order_id, item.id)}><Button type="submit" variant="outline">Reintentar este aviso</Button></form>}</div>)}</section>
      <p className="text-sm text-muted-foreground">Los avisos a espacios y artistas siguen retenidos hasta que se apruebe su política de destinatarios. El reintento no crea nuevas entradas.</p>
    </Card>}
  </main>;
}
