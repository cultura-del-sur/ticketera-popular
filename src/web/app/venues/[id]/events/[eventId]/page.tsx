import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { EventShowcase } from "@/components/event-showcase";
import { publicApiGet } from "@/lib/api";
import type { PublicEvent } from "@/lib/public-offers";

export default async function PublicEventPage({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const response = await publicApiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/`);
  if (response.status === 404) return <main className="ticket-public"><Alert>Este evento no está disponible.</Alert></main>;
  if (!response.ok) return <main className="ticket-public"><Alert>No pudimos cargar el evento. Reintentá actualizando la página.</Alert></main>;
  const event = await response.json() as PublicEvent;
  if (event.venue_slug !== id) redirect(`/venues/${event.venue_slug}/events/${eventId}`);
  return <EventShowcase event={event} venueSlug={event.venue_slug} />;
}
