import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { SalesReportView, type SalesReport } from "@/components/sales-report";
import { apiGet } from "@/lib/api";
import { RenderControls } from "./render-controls";

type Filters = { performance_id?: string; channel?: string; export_error?: string };

export default async function VenueSalesPage({ params, searchParams }: { params: Promise<{ id: string; eventId: string }>; searchParams: Promise<Filters> }) {
  const { id, eventId } = await params;
  const filters = await searchParams;
  const query = new URLSearchParams();
  if (filters.performance_id) query.set("performance_id", filters.performance_id);
  if (filters.channel) query.set("channel", filters.channel);
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/sales/${query.size ? `?${query}` : ""}`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-5xl space-y-4 p-6"><Alert>No tenés acceso a este reporte.</Alert><Link className="underline" href="/workspace">Volver al espacio de trabajo</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-5xl space-y-4 p-6"><Alert>No pudimos cargar el reporte. Revisá los filtros y actualizá la página para reintentar.</Alert><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}/sales`}>Reintentar sin filtros</Link></main>;
  const report = await response.json() as SalesReport;
  return <main className="mx-auto max-w-5xl space-y-6 p-6"><Link className="underline" href={`/workspace/venues/${id}/events/${eventId}`}>Volver al evento</Link>
    {filters.export_error && <Alert>No pudimos descargar el archivo. Revisá tu acceso y reintentá.</Alert>}
    <Link className="inline-block rounded-md bg-primary px-4 py-3 font-medium text-primary-foreground" href={`/workspace/venues/${id}/events/${eventId}/sales/export${query.size ? `?${query}` : ""}`}>Descargar CSV con estos filtros</Link>
    <SalesReportView report={report} />
    <RenderControls venueId={id} eventId={eventId} performances={report.performances} timezone={report.event.venue_timezone} /></main>;
}
