import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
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
  return <main className="mx-auto max-w-3xl space-y-5 p-6"><Link className="underline" href="/workspace/door">Volver a mis funciones de puerta</Link><Card className="space-y-3 p-6"><h1 className="text-2xl font-semibold">Puerta · {performance.event_title}</h1><p>Espacio: {performance.venue.name}</p><p>Inicio local: {performance.starts_at_local.replace("T", " ")} ({performance.venue.timezone})</p></Card><section className="space-y-4"><h2 className="text-xl font-semibold">Buscar entradas</h2><form method="get" className="flex flex-wrap items-end gap-3"><label className="block">Nombre de comprador o código corto<input name="q" defaultValue={search} minLength={2} maxLength={100} required className="mt-1 block w-full rounded-md border px-3 py-2" /></label><button type="submit" className="rounded-md bg-primary px-4 py-2 text-primary-foreground">Buscar</button></form>{search.length > 0 && search.length < 2 && <Alert>Ingresá al menos dos caracteres para buscar.</Alert>}{searchError?.code === "paper_mode" ? <Alert>Esta función está bloqueada en modo papel. Consultá la lista impresa; la búsqueda digital está deshabilitada.</Alert> : resultResponse && !resultResponse.ok ? <Alert>No pudimos confirmar los resultados de la búsqueda. Conservamos tu consulta; reintentá.</Alert> : null}{tickets?.length === 0 && <Alert>No encontramos entradas para esa búsqueda en esta función.</Alert>}{tickets && tickets.length > 0 && <><p role="status">{tickets.length} resultado{tickets.length === 1 ? "" : "s"} para esta función. Revisá el estado antes de confirmar.</p><DoorDesk performanceId={performanceId} tickets={tickets} /></>}</section><section className="space-y-4"><h2 className="text-xl font-semibold">Venta en efectivo conectada</h2>{cashResponse && !cashResponse.ok && <Alert>No pudimos cargar las ventas recientes. Reintentá actualizando la página.</Alert>}<CashSaleForm performanceId={performanceId} venueTimezone={performance.venue.timezone} recent={recentCash} /></section></main>;
}
