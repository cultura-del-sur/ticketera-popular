import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import { DoorDesk, type DoorTicket } from "./desk";
import { CashSaleForm } from "./cash-sale-form";
import type { SavedCashSale } from "./cash-sale-action";

type DoorPerformance = { id: string; event_title: string; venue: { name: string; timezone: string }; starts_at_local: string };

export default async function DoorPerformancePage({ params, searchParams }: { params: Promise<{ performanceId: string }>; searchParams: Promise<{ q?: string }> }) {
  const { performanceId } = await params;
  const { q } = await searchParams;
  const response = await apiGet(`/door/performances/${encodeURIComponent(performanceId)}/`);
  if (!response || response.status === 403 || response.status === 404) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No tenés acceso a esta función de puerta o tu asignación fue revocada.</Alert><Link className="underline" href="/workspace/door">Volver a mis funciones de puerta</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No pudimos cargar la función de puerta.</Alert><Link className="underline" href="/workspace/door">Volver a mis funciones de puerta</Link></main>;
  const performance = await response.json() as DoorPerformance;
  const search = typeof q === "string" ? q.trim() : "";
  const resultResponse = search.length >= 2 ? await apiGet(`/door/performances/${encodeURIComponent(performanceId)}/tickets/?q=${encodeURIComponent(search)}`, AbortSignal.timeout(8000)) : null;
  const tickets = resultResponse?.ok ? await resultResponse.json() as DoorTicket[] : null;
  const searchError = resultResponse && !resultResponse.ok ? await resultResponse.json().catch(() => ({})) as { code?: string } : null;
  const cashResponse = await apiGet(`/door/performances/${encodeURIComponent(performanceId)}/cash-sales/`);
  const recentCash = cashResponse?.ok ? await cashResponse.json() as SavedCashSale[] : [];
  return <main className="workspace-ops-page workspace-door-desk mx-auto">
    <Link className="workspace-ops-back" href="/workspace/door">← Volver a mis funciones de puerta</Link>
    <header className="workspace-ops-header"><p className="workspace-eyebrow">CONTROL DE INGRESO · EN LÍNEA</p><h1>Puerta · {performance.event_title}<span className="workspace-title-accent">.</span></h1><p>{performance.venue.name} · {performance.starts_at_local.replace("T", " ")} ({performance.venue.timezone})</p></header>
    <div className="workspace-door-grid"><section className="workspace-ops-panel space-y-4"><p className="workspace-eyebrow">01 · VERIFICACIÓN</p><h2>Buscar entradas</h2><p>Buscá por nombre de comprador o código corto. Revisá el estado antes de confirmar un ingreso.</p><form method="get" className="workspace-ops-search"><label>Nombre o código<input name="q" defaultValue={search} minLength={2} maxLength={100} required className="mt-1 block w-full rounded-md border px-3 py-2" /></label><button type="submit">Buscar</button></form>{search.length > 0 && search.length < 2 && <Alert>Ingresá al menos dos caracteres para buscar.</Alert>}{searchError?.code === "paper_mode" ? <Alert>Esta función está bloqueada en modo papel. Consultá la lista impresa; la búsqueda digital está deshabilitada.</Alert> : resultResponse && !resultResponse.ok ? <Alert>No pudimos confirmar los resultados de la búsqueda. Conservamos tu consulta; reintentá.</Alert> : null}{tickets?.length === 0 && <Alert>No encontramos entradas para esa búsqueda en esta función.</Alert>}{tickets && tickets.length > 0 && <><p role="status">{tickets.length} resultado{tickets.length === 1 ? "" : "s"} para esta función.</p><DoorDesk performanceId={performanceId} tickets={tickets} /></>}</section>
    <section className="workspace-ops-panel space-y-4"><p className="workspace-eyebrow">02 · CAJA</p><h2>Venta en efectivo</h2><p>Registrá una venta conectada para esta función.</p>{cashResponse && !cashResponse.ok && <Alert>No pudimos cargar las ventas recientes. Reintentá actualizando la página.</Alert>}<CashSaleForm performanceId={performanceId} venueTimezone={performance.venue.timezone} recent={recentCash} /></section></div>
  </main>;
}
