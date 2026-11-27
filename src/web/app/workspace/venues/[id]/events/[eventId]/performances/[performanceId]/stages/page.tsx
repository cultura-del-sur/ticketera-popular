import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import type { Performance } from "../../actions";
import type { StageResponse } from "./actions";
import { StageForm } from "./stage-form";

export default async function StagesPage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const base = `/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/`;
  const performanceResponse = await apiGet(base);
  if (!performanceResponse || performanceResponse.status === 403) return <main className="mx-auto max-w-3xl p-6"><Alert>No tenés acceso a esta función.</Alert></main>;
  if (!performanceResponse.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la función.</Alert></main>;
  const stageResponse = await apiGet(`${base}sales-stages/`);
  if (!stageResponse?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar las etapas. Reintentá actualizando la página.</Alert></main>;
  const performance = await performanceResponse.json() as Performance;
  const stages = await stageResponse.json() as StageResponse;
  return <main className="performance-page mx-auto"><Link className="performance-back" href={`/workspace/venues/${id}/events/${eventId}/performances/${performanceId}`}>← Volver a la función</Link>
    <header className="performance-hero"><div><p className="performance-eyebrow">PROGRAMACIÓN · VENTA</p><h1>Preventas y etapas<em>.</em></h1><p>Definí cuándo abre cada etapa, cuánto cuesta la entrada y cuántas hay disponibles.</p></div><span className="performance-state">Capacidad: {performance.capacity}</span></header>
    <div className="performance-layout"><section className="performance-panel" aria-labelledby="stages-form-title"><div className="performance-panel-heading"><span className="performance-panel-number">01</span><div><p className="performance-eyebrow">CONFIGURACIÓN</p><h2 id="stages-form-title">Aperturas y cupos</h2><p>Ordená las etapas según la fecha en que se habilita cada precio.</p></div></div><StageForm venueId={id} eventId={eventId} performanceId={performanceId} timezone={performance.venue_timezone} capacity={performance.capacity} initial={stages} /></section>
      <aside className="performance-aside"><p className="performance-eyebrow">CÓMO FUNCIONA</p><h2>Venta por etapas.</h2><ol><li>Primera etapa: preventa con precio y cupo propios, si querés ofrecerla.</li><li>Siguiente etapa: venta general u otra preventa, con una fecha de apertura posterior.</li><li>Las entradas sin vender de etapas anteriores pasan a la etapa activa.</li></ol><p>Usá la hora local del espacio. La suma de cupos no puede superar la capacidad de la función.</p></aside></div>
  </main>;
}
