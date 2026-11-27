import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { apiGet } from "@/lib/api";
import { verifyPaymentDestination } from "./actions";

type PaymentDestination = { ready: boolean; environment: string | null; seller_id?: string | null; reason: string };
const readinessMessages: Record<string, string> = {
  ready: "La cuenta vendedora fue verificada y puede recibir pagos.",
  not_configured: "La cuenta de cobros todavía no fue configurada.",
  missing_credentials: "Falta configurar la credencial de esta cuenta.",
  return_url_missing: "Falta configurar la dirección de regreso del pago.",
  live_disabled: "Los pagos reales todavía no están habilitados.",
  credential_changed: "La credencial cambió y necesita una nueva verificación.",
  unverified: "La cuenta vendedora necesita verificación.",
  seller_mismatch: "La credencial corresponde a otra cuenta vendedora.",
};

export default async function PaymentPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ error?: string; verified?: string }> }) {
  const { id } = await params;
  const { error, verified } = await searchParams;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/payment-destination/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a la configuración de cobros de este espacio.</Alert><Link className="underline" href="/workspace">Mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar el estado de cobros. Reintentá actualizando la página.</Alert></main>;
  const destination = await response.json() as PaymentDestination;
  return <main className="mgmt-page mx-auto"><Link className="mgmt-back" href={`/workspace/venues/${id}`}>← Volver al espacio</Link><header className="mgmt-header"><div><p className="mgmt-eyebrow">COBROS · CONFIGURACIÓN</p><h1>Cuenta de cobros<span>.</span></h1><p>Consultá si el espacio está listo para recibir pagos en línea.</p></div><span className="mgmt-status" data-ready={destination.ready}>{destination.ready ? "Lista para pagos" : "Aún no disponible"}</span></header><div className="mgmt-two-column"><section className="mgmt-panel"><div className="mgmt-panel-heading"><p className="mgmt-eyebrow">ESTADO ACTUAL</p><h2>{destination.ready ? "La cuenta está lista" : "Falta completar la configuración"}</h2><p>{readinessMessages[destination.reason] ?? "No pudimos determinar el estado de la cuenta."}</p></div><dl className="mgmt-facts"><div><dt>Ambiente</dt><dd>{destination.environment ?? "Sin configurar"}</dd></div>{destination.seller_id && <div><dt>Cuenta de la sede</dt><dd>{destination.seller_id}</dd></div>}</dl>{error && <Alert>No pudimos verificar la cuenta. Revisá la configuración o reintentá.</Alert>}{verified && <Alert>Verificación solicitada. Estado actualizado desde el servidor.</Alert>}<form action={verifyPaymentDestination.bind(null, id)}><Button type="submit" variant="outline">Verificar configuración</Button></form></section><aside className="mgmt-aside"><p className="mgmt-eyebrow">SEGURIDAD</p><h2>Datos protegidos.</h2><p>La cuenta y las credenciales se configuran por una persona administradora de la plataforma. Esta pantalla solo muestra su estado y no revela secretos.</p></aside></div></main>;
}
