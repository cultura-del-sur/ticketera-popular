import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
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
  return <main className="mgmt-page mx-auto">
    <Link className="mgmt-back" href={`/workspace/venues/${id}`}>← Volver al espacio</Link>
    <header className="mgmt-header"><div><p className="mgmt-eyebrow">ENTRADAS · ASISTENCIA AL COMPRADOR</p><h1>Entregas de entradas<span>.</span></h1><p>Encontrá un pedido para revisar las entradas emitidas y el estado de sus avisos.</p></div></header>
    <section className="mgmt-panel mgmt-search-panel"><div className="mgmt-panel-heading"><p className="mgmt-eyebrow">BUSCAR PEDIDO</p><h2>Referencia del pedido</h2><p>Ingresá el identificador que recibió la persona compradora.</p></div>
      <form method="get" className="mgmt-search-form"><label>Referencia<input required name="order_id" defaultValue={orderId} /></label><Button type="submit">Buscar pedido</Button></form>
      {query.retried && <Alert>El aviso se reencoló. El worker volverá a intentar el envío.</Alert>}
      {query.error && <Alert>No pudimos reencolar el aviso. Revisá el estado y reintentá.</Alert>}
      {accessDenied && <Alert>No tenés acceso a este pedido del espacio activo.</Alert>}
      {notFound && <Alert>No encontramos un pedido con esa referencia en este espacio.</Alert>}
      {loadError && <Alert>No pudimos consultar la entrega. Actualizá la página para reintentar.</Alert>}
    </section>
    {status && <div className="mgmt-delivery-layout"><section className="mgmt-panel"><div className="mgmt-panel-heading"><p className="mgmt-eyebrow">RESULTADO</p><h2>Pedido encontrado</h2><p className="mgmt-break">{status.order_id}</p></div><dl className="mgmt-facts"><div><dt>Comprador</dt><dd className="mgmt-break">{status.buyer_email}</dd></div><div><dt>Estado del pedido</dt><dd>{status.order_status === "issued" ? "Entradas emitidas" : status.order_status}</dd></div></dl>{status.tickets.length > 0 && <section className="mgmt-ticket-section"><h3>Entradas existentes</h3><ul>{status.tickets.map((ticket) => <li key={ticket.id}><strong className="mgmt-code">{ticket.human_code}</strong><span>{ticket.status === "valid" ? "Válida" : ticket.status}</span></li>)}</ul></section>}</section>
      <section className="mgmt-panel"><div className="mgmt-panel-heading"><p className="mgmt-eyebrow">COMUNICACIONES</p><h2>Avisos del pedido</h2><p>Consultá los intentos de envío asociados a este pedido.</p></div>{status.notifications.length === 0 && <p>No hay avisos registrados.</p>}<ul className="mgmt-notice-list">{status.notifications.map((item) => <li key={item.id}><div className="mgmt-notice-heading"><strong>{kindLabel[item.kind] ?? item.kind}</strong><span>{stateLabel[item.state] ?? item.state}</span></div><p className="mgmt-break">{item.recipient}</p><p>Intentos: {item.attempts}{item.sent_at ? ` · Enviado: ${new Date(item.sent_at).toLocaleString("es-AR")}` : ""}{item.next_attempt_at ? ` · Próximo intento: ${new Date(item.next_attempt_at).toLocaleString("es-AR")}` : ""}</p>{item.last_error_class && <p>Último error: {item.last_error_class}</p>}{item.kind === "buyer_confirmation" && item.state === "failed" && <form action={retryDelivery.bind(null, id, status.order_id, item.id)}><Button type="submit" variant="outline">Reintentar este aviso</Button></form>}</li>)}</ul><p className="mgmt-note">Los avisos a espacios y artistas siguen retenidos hasta que se apruebe su política de destinatarios. El reintento no crea nuevas entradas.</p></section></div>}
  </main>;
}
