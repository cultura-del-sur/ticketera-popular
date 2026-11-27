import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import { type AttendanceStatus } from "./actions";
import { AttendanceForm } from "./attendance-form";

export default async function PaperAttendancePage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const base = `/workspace/venues/${id}/events/${eventId}/performances/${performanceId}/paper`;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/performances/${encodeURIComponent(performanceId)}/paper/attendance/`);
  if (!response || response.status === 403) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>Solo la administración del espacio puede registrar marcas de papel.</Alert><Link className="underline" href={base}>Volver al control en papel</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>La lista bloqueada no está disponible.</Alert><Link className="underline" href={base}>Volver al control en papel</Link></main>;
  const initial = await response.json() as AttendanceStatus;
  return <main className="workspace-ops-page mx-auto space-y-6"><Link className="underline" href={base}>Volver al control en papel</Link><header className="space-y-2"><h1 className="text-2xl font-semibold">Registrar asistencia de la lista en papel</h1><p>{initial.event_title} · Lista generada el {new Date(initial.snapshot_generated_at).toLocaleString("es-AR")}</p><p>Marcá solo las entradas que figuran tildadas en la lista impresa. Los pagos pendientes y las ventas en efectivo se registran por separado.</p></header><AttendanceForm venueId={id} eventId={eventId} performanceId={performanceId} initial={initial} /></main>;
}
