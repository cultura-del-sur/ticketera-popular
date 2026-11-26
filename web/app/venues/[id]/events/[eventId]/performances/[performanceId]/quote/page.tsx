import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { publicApiGet } from "@/lib/api";
import { offerLabel, type PublicEvent } from "@/lib/public-offers";
import { QuoteForm } from "./quote-form";

export default async function QuotePage({ params }: { params: Promise<{ id: string; eventId: string; performanceId: string }> }) {
  const { id, eventId, performanceId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="mx-auto max-w-3xl p-6"><Alert>Esta oferta no está disponible.</Alert></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la oferta.</Alert></main>;
  const event = await response.json() as PublicEvent & { max_tickets_per_order?: number };
  const performance = event.performances.find((item) => item.id === performanceId);
  if (!performance) return <main className="mx-auto max-w-3xl p-6"><Alert>Esta función no está disponible.</Alert></main>;
  if (performance.availability.state !== "available") return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>{offerLabel(performance.availability.state)}. No hay un precio vigente para pagar. Consultá la función antes de pedir una nueva cotización.</Alert><Link className="underline" href={`/venues/${id}/events/${eventId}/performances/${performanceId}`}>Revisar disponibilidad de la función</Link></main>;
  return <main className="mx-auto max-w-3xl space-y-6 p-4 sm:p-6"><Link className="underline" href={`/venues/${id}/events/${eventId}/performances/${performanceId}`}>Volver a la función</Link><Card className="space-y-5 p-4 sm:p-6"><h1 className="text-2xl font-semibold">Revisar precio · {event.title}</h1><p>{performance.starts_at_local.replace("T", " ")} ({performance.venue_timezone})</p><QuoteForm performanceId={performanceId} maxQuantity={event.max_tickets_per_order ?? 1} /></Card></main>;
}
