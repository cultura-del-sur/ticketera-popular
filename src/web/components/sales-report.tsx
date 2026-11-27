import { Alert } from "@/components/ui/alert";
import "./sales-report.css";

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

function money(minor: number) { return `ARS ${new Intl.NumberFormat("es-AR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(minor / 100)}`; }
function date(value: string, zone: string) { return new Date(value).toLocaleString("es-AR", { dateStyle: "short", timeStyle: "short", timeZone: zone }); }
function channel(value: string) { return value === "invitation" ? "Invitación" : value === "cash" ? "Efectivo" : "Online"; }
function outcome(value: string) {
  return ({ approved: "Aprobado", pending: "Pendiente", failed: "Fallido", unknown: "Sin confirmar", not_required: "No requiere pago", cash_collected: "Efectivo cobrado" } as Record<string, string>)[value] ?? value;
}
function adjustmentKind(value: string) {
  return ({ refund: "Reembolso", cancellation: "Cancelación", chargeback: "Contracargo", processor_deduction: "Deducción del procesador" } as Record<string, string>)[value] ?? value;
}

function TotalsSummary({ totals, filtered }: { totals: Totals; filtered: boolean }) {
  return <section className="sales-summary" aria-label={filtered ? "Resumen de la selección" : "Resumen del evento"}>
    <div><p className="sales-eyebrow">{filtered ? "SELECCIÓN ACTUAL" : "TOTAL DEL EVENTO"}</p><strong>{totals.tickets}</strong><span>entradas emitidas</span></div>
    <dl>
      <div><dt>Importe de entradas</dt><dd>{money(totals.original_price_minor)}</dd></div>
      <div><dt>Descuentos</dt><dd>{money(totals.discount_minor)}</dd></div>
      <div><dt>Cargos de servicio</dt><dd>{money(totals.service_fee_minor)}</dd></div>
      <div className="sales-summary-total"><dt>Total registrado</dt><dd>{money(totals.total_minor)}</dd></div>
    </dl>
  </section>;
}

export function SalesReportView({ report }: { report: SalesReport }) {
  const showDate = (value: string) => date(value, report.event.venue_timezone);
  const performanceDates = new Map(report.performances.map((performance) => [performance.id, showDate(performance.starts_at)]));
  const renderedDates = new Map(report.performances.map((performance) => [performance.id, performance.rendered_at ? showDate(performance.rendered_at) : null]));
  const filtered = Boolean(report.filters.performance_id || report.filters.channel);
  const visibleTotals = filtered ? report.filtered_totals : report.event_totals;
  return <div className="sales-report">
    <header className="sales-report-heading"><p className="sales-eyebrow">RESULTADOS · {report.event.venue_name}</p><h1>Ventas de {report.event.title}<span>.</span></h1><p>Entradas emitidas y recaudación registrada para este evento.</p><small>Corte: {showDate(report.generated_at)} ({report.event.venue_timezone}). Los importes son históricos; el estado del pago refleja la última observación.</small></header>
    {report.freshness === "stale" && <Alert>Hay pagos pendientes o sin confirmar con una verificación desactualizada. Corte: {showDate(report.generated_at)}. Actualizá esta página más tarde.</Alert>}
    {report.payment_adjustments.length > 0 && <Alert>Hay ajustes del proveedor separados de la venta. Los importes originales no incluyen reembolsos, contracargos ni deducciones del procesador.</Alert>}
    {report.payment_exceptions.length > 0 && <Alert>Hay pagos aprobados sin entradas emitidas. Se muestran aparte y no están incluidos en los totales de entradas vendidas.</Alert>}
    <form method="get" className="sales-filters">
      <div><label htmlFor="sales-performance">Función</label><select id="sales-performance" name="performance_id" defaultValue={report.filters.performance_id ?? ""}><option value="">Todas las funciones</option>{report.performances.map((performance) => <option key={performance.id} value={performance.id}>{performanceDates.get(performance.id)}</option>)}</select></div>
      <div><label htmlFor="sales-channel">Canal</label><select id="sales-channel" name="channel" defaultValue={report.filters.channel ?? ""}><option value="">Todos los canales</option><option value="online">Online</option><option value="invitation">Invitación</option><option value="cash">Efectivo</option></select></div>
      <button type="submit">Aplicar filtros</button>
    </form>
    <TotalsSummary totals={visibleTotals} filtered={filtered} />
    {filtered && <p className="sales-filter-note">El resumen y la tabla muestran solo las entradas de los filtros aplicados. <a href="?">Ver todo el evento</a></p>}
    {report.performance_totals.length > 0 && <details className="sales-breakdown"><summary>Ver desglose por función</summary><div className="sales-breakdown-grid">{report.performance_totals.map((totals) => <div key={totals.performance_id}><div><strong>{performanceDates.get(totals.performance_id) ?? "Función"}</strong><small>{renderedDates.get(totals.performance_id) ? `Realizada el ${renderedDates.get(totals.performance_id)}` : "Aún no marcada como realizada"}</small></div><dl><div><dt>Entradas</dt><dd>{totals.tickets}</dd></div><div><dt>Precio original</dt><dd>{money(totals.original_price_minor)}</dd></div><div><dt>Descuento</dt><dd>{money(totals.discount_minor)}</dd></div><div><dt>Tarifa</dt><dd>{money(totals.service_fee_minor)}</dd></div><div><dt>Total</dt><dd>{money(totals.total_minor)}</dd></div></dl></div>)}</div></details>}
    <section className="sales-entries" aria-labelledby="sales-entries-title"><div className="sales-section-heading"><div><p className="sales-eyebrow">DETALLE</p><h2 id="sales-entries-title">Entradas vendidas</h2></div><span>{report.rows.length} fila{report.rows.length === 1 ? "" : "s"}</span></div>{report.rows.length === 0 ? <Alert>No hay entradas emitidas para este filtro.</Alert> : <><p className="sales-scroll-hint">Deslizá la tabla para ver todas las columnas.</p><div className="sales-table-scroll" role="region" aria-label="Tabla de entradas vendidas" tabIndex={0}><table className="sales-table"><caption className="sr-only">Entradas emitidas de {report.event.title}</caption><thead><tr><th scope="col">Venta</th><th scope="col">Función</th><th scope="col">Canal y pago</th><th scope="col">Comprador</th><th scope="col" className="sales-number">Precio</th><th scope="col" className="sales-number">Descuento</th><th scope="col" className="sales-number">Tarifa</th><th scope="col" className="sales-number">Total</th></tr></thead><tbody>{report.rows.map((row) => <tr key={row.ticket_id}><td><strong>{row.sale_on ? row.sale_on : row.sale_at ? showDate(row.sale_at) : "Sin fecha"}</strong><small>Pedido {row.order_id.slice(0, 8)} · Entrada {row.ticket_id.slice(0, 8)}</small>{row.sale_on && row.recorded_at && <small>Cargado {showDate(row.recorded_at)}</small>}</td><td>{performanceDates.get(row.performance_id) ?? row.performance_id}</td><td><strong>{channel(row.channel)}</strong><small>{outcome(row.payment_outcome)}</small>{row.channel === "cash" && <small>{row.provenance === "connected" ? "Efectivo conectado" : "Registrado después"}</small>}</td><td>{row.channel === "cash" ? <span className="sales-muted">Sin datos requeridos</span> : <><strong>{row.buyer_name}</strong><small>{row.buyer_email}</small></>}</td><td className="sales-number">{money(row.original_price_minor)}</td><td className="sales-number">{money(row.discount_minor)}</td><td className="sales-number">{money(row.service_fee_minor)}</td><td className="sales-number sales-row-total">{money(row.total_minor)}</td></tr>)}</tbody></table></div></>}</section>
    {report.attendance.length > 0 && <section className="space-y-3"><h2 className="text-lg font-semibold">Asistencia registrada por separado</h2><p className="text-sm">Estos ingresos no agregan ventas ni importes al reporte.</p><ul className="space-y-2">{report.attendance.map((item, index) => <li key={`${item.kind}-${item.order_id}-${index}`} className="rounded-md border p-3">{item.kind === "paper" ? "Ingreso según lista en papel" : "Comprador pendiente admitido"} · {item.quantity} ingreso{item.quantity === 1 ? "" : "s"} · {showDate(item.admitted_at)} · función {performanceDates.get(item.performance_id) ?? item.performance_id}<p className="text-sm">Registro: {showDate(item.recorded_at)} · pedido {item.order_id}</p></li>)}</ul></section>}
    {report.payment_exceptions.length > 0 && <section className="space-y-3"><h2 className="text-lg font-semibold">Pagos aprobados sin entrada</h2><ul className="space-y-2">{report.payment_exceptions.map((item) => <li key={item.order_id} className="rounded-md border p-3"><p>Pedido {item.order_id} · {item.quantity} entradas · {money(item.total_minor)}</p><p>Función: {performanceDates.get(item.performance_id) ?? item.performance_id} · Motivo: {item.reason}</p><p>Registrado: {showDate(item.created_at)} · {item.resolved_at ? `Resuelto: ${showDate(item.resolved_at)}` : "Sin resolver"}</p></li>)}</ul></section>}
    {report.payment_adjustments.length > 0 && <section className="space-y-3"><h2 className="text-lg font-semibold">Ajustes del proveedor</h2><ul className="space-y-2">{report.payment_adjustments.map((item, index) => <li key={`${item.order_id}-${item.kind}-${index}`} className="rounded-md border p-3"><p>Pedido {item.order_id} · {adjustmentKind(item.kind)}{item.provider_status ? ` · ${item.provider_status}` : ""}</p><p>Importe informado: {item.amount_minor === null ? "Sin dato" : money(item.amount_minor)}</p><p>Observado: {showDate(item.observed_at)}</p></li>)}</ul></section>}
    {report.unavailable_channels.includes("cash") && <p className="text-sm text-muted-foreground">Las ventas en efectivo aún no tienen registro en este sistema y no están incluidas en los totales.</p>}
  </div>;
}
