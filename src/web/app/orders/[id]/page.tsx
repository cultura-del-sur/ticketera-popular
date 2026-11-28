import Link from "next/link";
import "@/app/venues/public.css";
import { cookies } from "next/headers";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiBase } from "@/lib/api";
import { money } from "@/lib/public-offers";
import { OrderActions } from "./order-actions";

type Ticket = { id: string; human_code: string; status: string; qr_png_data_uri: string };
type OrderStatus = {
  id: string; venue_id: string; venue_slug: string; event_id: string; performance_id: string;
  status: "held" | "expired" | "issued" | "paid_unfulfilled";
  expires_at: string; quantity: number;
  price: { original_price_minor: number; discount_minor: number; service_fee_minor: number; total_minor: number; payment_required: boolean };
  payment: { status: "not_required" | "not_started" | "creating" | "pending" | "retry" | "failed" | "approved" };
  tickets: Ticket[];
};

function statusCopy(order: OrderStatus): { title: string; next: string } {
  if (order.status === "paid_unfulfilled") return {
    title: "Pago acreditado; entradas pendientes",
    next: "Tu pago fue confirmado, pero no se pudieron emitir las entradas. El espacio tiene un caso para revisarlo. Conservá esta referencia y contactalo; todavía no tenés entradas válidas.",
  };
  if (order.status === "issued") return {
    title: "Entradas emitidas",
    next: order.payment.status === "not_required"
      ? "Tu invitación está confirmada. Guardá los códigos de tus entradas."
      : "Tu pago fue confirmado por el servidor. Guardá los códigos de tus entradas.",
  };
  if (order.payment.status === "failed") return {
    title: "Pago no aprobado",
    next: "No se emitieron entradas. Revisá la oferta y solicitá una nueva cotización antes de intentar otra compra.",
  };
  if (order.status === "expired") return {
    title: "Reserva vencida",
    next: order.payment.status === "pending" || order.payment.status === "approved"
      ? "El pago aún puede estar en revisión. Actualizá el estado; si se acredita, el espacio revisará si puede emitir tus entradas. No hagas otra compra hasta conocer el resultado."
      : "No se emitieron entradas. Podés volver a la función para consultar precio y disponibilidad actuales.",
  };
  if (order.payment.status === "retry") return {
    title: "No pudimos confirmar el pago",
    next: "El proveedor no respondió al iniciar el pago. Reintentá con esta reserva o actualizá el estado.",
  };
  if (order.payment.status === "not_started" || order.payment.status === "not_required") return {
    title: "Reserva registrada",
    next: "La reserva todavía no tiene entradas emitidas. Usá el botón para completar el pago o confirmar la invitación antes de que venza.",
  };
  return {
    title: "Pago pendiente de confirmación",
    next: "Estamos esperando la confirmación del proveedor. Actualizá esta página más tarde; el regreso del navegador no confirma la compra.",
  };
}

export default async function OrderPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const token = (await cookies()).get(`order_access_${id}`)?.value;
  if (!token) return <main className="ticket-public"><Alert>No encontramos acceso a este pedido. Usá el enlace y la sesión con que hiciste la reserva.</Alert></main>;
  const response = await fetch(`${apiBase}/api/v1/public/orders/${encodeURIComponent(id)}/`, {
    headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  }).catch(() => new Response(null, { status: 503 }));
  if (response.status === 404) return <main className="ticket-public"><Alert>Este pedido no está disponible.</Alert></main>;
  if (!response.ok) return <main className="ticket-public"><Alert>No pudimos consultar el pedido. Todavía no podemos confirmar la compra. Actualizá la página para reintentar.</Alert><a className="underline" href={`/orders/${encodeURIComponent(id)}/`}>Actualizar estado</a></main>;
  const order = await response.json().catch(() => null) as OrderStatus | null;
  if (!order || typeof order.id !== "string" || !order.payment || !order.price || !Array.isArray(order.tickets)) {
    return <main className="ticket-public"><Alert>No pudimos leer el estado del pedido. Todavía no podemos confirmar la compra. Actualizá la página para reintentar.</Alert><a className="underline" href={`/orders/${encodeURIComponent(id)}/`}>Actualizar estado</a></main>;
  }
  const state = statusCopy(order);
  const offerHref = `/venues/${order.venue_slug}/events/${order.event_id}/performances/${order.performance_id}`;
  const issuedTickets = order.status === "issued" ? order.tickets.filter((ticket) => ticket.status === "valid") : [];
  return <main className="ticket-public">
    <Card className="public-status-card space-y-4 p-4 sm:p-6">
      <p className="public-eyebrow">Tu compra</p><h1 className="public-subtitle">Estado del pedido</h1>
      <p className="public-reference break-all text-sm">Referencia: {order.id}</p>
      <section role="status" aria-live="polite" className="public-status-banner space-y-2 rounded-md border p-4" data-state={order.status}><h2 className="text-xl font-semibold">{state.title}</h2><p>{state.next}</p></section>
      <dl className="public-status-prices grid grid-cols-[1fr_auto] gap-x-4 gap-y-2"><dt>Precio original</dt><dd>{money(order.price.original_price_minor)}</dd><dt>Descuento</dt><dd>{money(order.price.discount_minor)}</dd><dt>Cargo de servicio</dt><dd>{money(order.price.service_fee_minor)}</dd><dt className="border-t pt-2 font-semibold">Total del pedido</dt><dd className="border-t pt-2 font-semibold">{money(order.price.total_minor)}</dd></dl>
      {(order.status === "held" || order.status === "expired") && <p>Vencimiento de reserva: {new Date(order.expires_at).toLocaleString("es-AR")}</p>}
      {order.status === "held" && <OrderActions orderId={order.id} paymentRequired={order.price.payment_required} paymentStatus={order.payment.status} />}
      <div className="public-status-links flex flex-wrap gap-4"><a className="underline" href={`/orders/${encodeURIComponent(id)}/`}>Actualizar estado</a><Link className="underline" href={offerHref}>Ver la función y consultar disponibilidad</Link></div>
      <Alert>El regreso desde Mercado Pago no confirma por sí solo la compra. Este estado viene del servidor.</Alert>
    </Card>
    {issuedTickets.length > 0 && <Card className="public-issued-tickets space-y-3 p-4 sm:p-6"><h2 className="text-xl font-semibold">Tus entradas ({issuedTickets.length})</h2><p>Guardá un código por persona para presentarlo en el ingreso.</p><ul className="grid gap-3 sm:grid-cols-2">{issuedTickets.map((ticket) => <li key={ticket.id} className="public-status-banner space-y-2 rounded-md border p-4" data-state={order.status}><p className="text-sm">Entrada válida</p><strong className="select-all font-mono text-2xl tracking-wider">{ticket.human_code}</strong><img className="mx-auto size-52" src={ticket.qr_png_data_uri} alt={`QR de la entrada ${ticket.human_code}`} /></li>)}</ul></Card>}
  </main>;
}
