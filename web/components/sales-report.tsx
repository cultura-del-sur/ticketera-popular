import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";

export type SalesReport = {
  event: { id: string; title: string; venue_id: string; venue_name: string; venue_timezone: string };
  generated_at: string; freshness: "snapshot" | "stale"; unresolved_payments: number;
  filters: { performance_id: string | null; channel: string | null };
  performances: { id: string; starts_at: string; rendered_at: string | null }[];
  event_totals: Totals; filtered_totals: Totals;
  performance_totals: ({ performance_id: string } & Totals)[];
  rows: {
    ticket_id: string; order_id: string; performance_id: string; sale_at: string | null;
    sale_on: string | null; recorded_at: string | null;
    channel: string; provenance: string | null; buyer_name: string; buyer_email: string;
    original_price_minor: number; discount_minor: number; service_fee_minor: number;
    total_minor: number; payment_outcome: string;
  }[];
  payment_adjustments: { order_id: string; kind: string; amount_minor: number | null;
    currency: string; provider_status: string | null; observed_at: string }[];
  payment_exceptions: { order_id: string; performance_id: string; reason: string;
    quantity: number; total_minor: number; created_at: string; resolved_at: string | null }[];
  attendance: { kind: "paper" | "pending_buyer"; performance_id: string;
    ticket_id: string | null; order_id: string; quantity: number;
    admitted_at: string; recorded_at: string }[];
  unavailable_channels: string[];
};

type Totals = { tickets: number; original_price_minor: number; discount_minor: number;
  service_fee_minor: number; total_minor: number };

function money(minor: number) { return `ARS ${(minor / 100).toFixed(2)}`; }
function date(value: string, zone: string) { return new Date(value).toLocaleString("es-AR", { dateStyle: "short", timeStyle: "short", timeZone: zone }); }
function channel(value: string) { return value === "invitation" ? "Invitación" : value === "cash" ? "Efectivo" : "Online"; }
function outcome(value: string) {
  return ({ approved: "Aprobado", pending: "Pendiente", failed: "Fallido", unknown: "Sin confirmar", not_required: "No requiere pago", cash_collected: "Efectivo cobrado" } as Record<string, string>)[value] ?? value;
}
function adjustmentKind(value: string) {
  return ({ refund: "Reembolso", cancellation: "Cancelación", chargeback: "Contracargo", processor_deduction: "Deducción del procesador" } as Record<string, string>)[value] ?? value;
}

function TotalCard({ title, totals }: { title: string; totals: Totals }) {
  return <Card className="space-y-2 p-5"><h2 className="font-semibold">{title}</h2><p>{totals.tickets} entradas</p><dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm sm:grid-cols-4">
    <div><dt>Precio original</dt><dd className="font-medium">{money(totals.original_price_minor)}</dd></div>
    <div><dt>Descuento</dt><dd className="font-medium">{money(totals.discount_minor)}</dd></div>
    <div><dt>Tarifa</dt><dd className="font-medium">{money(totals.service_fee_minor)}</dd></div>
    <div><dt>Total pagado</dt><dd className="font-medium">{money(totals.total_minor)}</dd></div>
  </dl></Card>;
}

export function SalesReportView({ report }: { report: SalesReport }) {
  const showDate = (value: string) => date(value, report.event.venue_timezone);
  const performanceDates = new Map(report.performances.map((performance) => [performance.id, showDate(performance.starts_at)]));
  const renderedDates = new Map(report.performances.map((performance) => [performance.id, performance.rendered_at ? showDate(performance.rendered_at) : null]));
  return <div className="space-y-6">
    <header><h1 className="text-2xl font-semibold">Ventas de {report.event.title}</h1><p>{report.event.venue_name} · Registro compartido de entradas emitidas</p><p className="text-sm">Corte del reporte: {showDate(report.generated_at)} ({report.event.venue_timezone}). Los importes de venta son históricos; el estado del pago es la última observación registrada.</p></header>
    {report.freshness === "stale" && <Alert>Hay pagos pendientes o sin confirmar con una verificación desactualizada. Corte: {showDate(report.generated_at)}. Actualizá esta página más tarde.</Alert>}
    {report.payment_adjustments.length > 0 && <Alert>Hay ajustes del proveedor separados de la venta. Los importes originales no incluyen reembolsos, contracargos ni deducciones del procesador.</Alert>}
    {report.payment_exceptions.length > 0 && <Alert>Hay pagos aprobados sin entradas emitidas. Se muestran aparte y no están incluidos en los totales de entradas vendidas.</Alert>}
    <form method="get" className="flex flex-wrap items-end gap-3 rounded-md border p-4">
      <div><label htmlFor="sales-performance" className="block text-sm font-medium">Función</label><select id="sales-performance" name="performance_id" defaultValue={report.filters.performance_id ?? ""} className="min-h-11 rounded-md border px-3"><option value="">Todas</option>{report.performances.map((performance) => <option key={performance.id} value={performance.id}>{performanceDates.get(performance.id)}</option>)}</select></div>
      <div><label htmlFor="sales-channel" className="block text-sm font-medium">Canal</label><select id="sales-channel" name="channel" defaultValue={report.filters.channel ?? ""} className="min-h-11 rounded-md border px-3"><option value="">Todos</option><option value="online">Online</option><option value="invitation">Invitación</option><option value="cash">Efectivo</option></select></div>
      <button type="submit" className="min-h-11 rounded-md bg-primary px-4 text-primary-foreground">Aplicar filtros</button>
    </form>
    <div className="grid gap-3 sm:grid-cols-2"><TotalCard title="Total del evento, sin filtros" totals={report.event_totals} /><TotalCard title="Total de filas filtradas" totals={report.filtered_totals} /></div>
    <section className="space-y-3"><h2 className="text-lg font-semibold">Totales por función, sin filtros</h2>{report.performance_totals.length === 0 ? <Alert>Este evento todavía no tiene funciones.</Alert> : <div className="grid gap-3 sm:grid-cols-2">{report.performance_totals.map((totals) => <div key={totals.performance_id} className="space-y-2"><TotalCard title={performanceDates.get(totals.performance_id) ?? "Función"} totals={totals} /><p className="text-sm">{renderedDates.get(totals.performance_id) ? `Realizada el ${renderedDates.get(totals.performance_id)}` : "Aún no marcada como realizada"}</p></div>)}</div>}</section>
    <section className="space-y-3"><h2 className="text-lg font-semibold">Entradas vendidas</h2>{report.rows.length === 0 ? <Alert>No hay entradas emitidas para este filtro.</Alert> : <ul className="space-y-3">{report.rows.map((row) => <li key={row.ticket_id}><Card className="space-y-2 p-5"><div className="flex flex-wrap justify-between gap-2"><h3 className="font-semibold">{row.sale_on ? `Fecha real declarada: ${row.sale_on}` : row.sale_at ? showDate(row.sale_at) : "Fecha sin registrar"} · {channel(row.channel)}</h3><p>Pago: {outcome(row.payment_outcome)}</p></div><p>Función: {performanceDates.get(row.performance_id) ?? row.performance_id}</p>{row.channel === "cash" ? <p>Procedencia: {row.provenance === "connected" ? "Efectivo conectado" : "Efectivo registrado después"} · Sin datos de comprador requeridos{row.sale_on && row.recorded_at ? ` · Cargado: ${showDate(row.recorded_at)}` : ""}</p> : <p>Comprador: {row.buyer_name} · {row.buyer_email}</p>}<dl className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-4"><div><dt>Precio original</dt><dd>{money(row.original_price_minor)}</dd></div><div><dt>Descuento</dt><dd>{money(row.discount_minor)}</dd></div><div><dt>Tarifa</dt><dd>{money(row.service_fee_minor)}</dd></div><div><dt>Total pagado</dt><dd className="font-semibold">{money(row.total_minor)}</dd></div></dl></Card></li>)}</ul>}</section>
    {report.attendance.length > 0 && <section className="space-y-3"><h2 className="text-lg font-semibold">Asistencia registrada por separado</h2><p className="text-sm">Estos ingresos no agregan ventas ni importes al reporte.</p><ul className="space-y-2">{report.attendance.map((item, index) => <li key={`${item.kind}-${item.order_id}-${index}`} className="rounded-md border p-3">{item.kind === "paper" ? "Ingreso según lista en papel" : "Comprador pendiente admitido"} · {item.quantity} ingreso{item.quantity === 1 ? "" : "s"} · {showDate(item.admitted_at)} · función {performanceDates.get(item.performance_id) ?? item.performance_id}<p className="text-sm">Registro: {showDate(item.recorded_at)} · pedido {item.order_id}</p></li>)}</ul></section>}
    {report.payment_exceptions.length > 0 && <section className="space-y-3"><h2 className="text-lg font-semibold">Pagos aprobados sin entrada</h2><ul className="space-y-2">{report.payment_exceptions.map((item) => <li key={item.order_id} className="rounded-md border p-3"><p>Pedido {item.order_id} · {item.quantity} entradas · {money(item.total_minor)}</p><p>Función: {performanceDates.get(item.performance_id) ?? item.performance_id} · Motivo: {item.reason}</p><p>Registrado: {showDate(item.created_at)} · {item.resolved_at ? `Resuelto: ${showDate(item.resolved_at)}` : "Sin resolver"}</p></li>)}</ul></section>}
    {report.payment_adjustments.length > 0 && <section className="space-y-3"><h2 className="text-lg font-semibold">Ajustes del proveedor</h2><ul className="space-y-2">{report.payment_adjustments.map((item, index) => <li key={`${item.order_id}-${item.kind}-${index}`} className="rounded-md border p-3"><p>Pedido {item.order_id} · {adjustmentKind(item.kind)}{item.provider_status ? ` · ${item.provider_status}` : ""}</p><p>Importe informado: {item.amount_minor === null ? "Sin dato" : money(item.amount_minor)}</p><p>Observado: {showDate(item.observed_at)}</p></li>)}</ul></section>}
    {report.unavailable_channels.includes("cash") && <p className="text-sm text-muted-foreground">Las ventas en efectivo aún no tienen registro en este sistema y no están incluidas en los totales.</p>}
  </div>;
}
