import { cookies } from "next/headers";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiBase } from "@/lib/api";
import { money } from "@/lib/public-offers";

type OrderStatus = { id: string; status: string; expires_at: string; price: { total_minor: number }; payment: { status: string; attempt_id?: string } };

export default async function OrderPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const token = (await cookies()).get(`order_access_${id}`)?.value;
  if (!token) return <main className="mx-auto max-w-3xl p-6"><Alert>No encontramos acceso a este pedido. Usá el enlace y la sesión con que hiciste la reserva.</Alert></main>;
  const response = await fetch(`${apiBase}/api/v1/public/orders/${encodeURIComponent(id)}/`, {
    headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  }).catch(() => new Response(null, { status: 503 }));
  if (response.status === 404) return <main className="mx-auto max-w-3xl p-6"><Alert>Este pedido no está disponible.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos consultar el pedido. Actualizá la página para reintentar.</Alert></main>;
  const order = await response.json() as OrderStatus;
  const paymentLabels: Record<string, string> = { not_started: "Pago no iniciado", creating: "Preparando pago", pending: "Pago pendiente de confirmación", retry: "Pago pendiente de reintento" };
  return <main className="mx-auto max-w-3xl p-4 sm:p-6"><Card className="space-y-4 p-4 sm:p-6"><h1 className="text-2xl font-semibold">Estado del pedido</h1><p className="break-all">Referencia: {order.id}</p><p role="status">{order.status === "issued" ? "Entradas emitidas" : order.status === "expired" ? "Reserva vencida" : "Reserva registrada"} · {paymentLabels[order.payment.status] ?? order.payment.status}</p><p>Total de la reserva: {money(order.price.total_minor)}</p><p>Vencimiento de reserva: {new Date(order.expires_at).toLocaleString("es-AR")}</p><Alert>El regreso desde el proveedor de pago no confirma por sí solo la compra. Este estado viene del servidor.</Alert></Card></main>;
}
