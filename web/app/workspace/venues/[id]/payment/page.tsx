import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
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
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}`}>Volver al espacio</Link><Card className="space-y-4 p-6"><h1 className="text-2xl font-semibold">Cuenta de cobros</h1><p role="status" className="font-medium">{destination.ready ? "Lista para pagos" : "Aún no disponible para pagos"}</p><p>Ambiente: {destination.environment ?? "Sin configurar"}</p>{destination.seller_id && <p>Cuenta de la sede: {destination.seller_id}</p>}<p>{readinessMessages[destination.reason] ?? "No pudimos determinar el estado de la cuenta."}</p>{error && <Alert>No pudimos verificar la cuenta. Revisá la configuración o reintentá.</Alert>}{verified && <Alert>Verificación solicitada. Estado actualizado desde el servidor.</Alert>}<form action={verifyPaymentDestination.bind(null, id)}><Button type="submit" variant="outline">Verificar configuración</Button></form><p className="text-sm text-muted-foreground">La cuenta y las credenciales se provisionan por una persona administradora de la plataforma. Esta pantalla no muestra secretos.</p></Card></main>;
}
