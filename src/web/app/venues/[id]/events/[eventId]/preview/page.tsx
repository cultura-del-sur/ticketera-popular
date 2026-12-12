import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { EventShowcase } from "@/components/event-showcase";
import { apiGet } from "@/lib/api";
import type { PublicEvent, PublicPerformance } from "@/lib/public-offers";
import type { VenueEvent } from "@/app/workspace/venues/[id]/events/event-form";
import type { Performance } from "@/app/workspace/venues/[id]/events/[eventId]/performances/actions";

export const metadata = { robots: { index: false, follow: false } };

type PreviewPerformance = Performance & { availability: PublicPerformance["availability"]; upcoming: boolean };
type PreviewEvent = VenueEvent & { private: true; performances: PreviewPerformance[] };

export default async function PrivateEventPreview({ params }: { params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const backHref = `/workspace/venues/${id}/events/${eventId}`;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}/preview/`);
  if (!response || response.status === 403) return <main className="ticket-public"><Alert>Iniciá sesión con acceso a este espacio para ver la vista previa.</Alert><Link className="public-back" href="/login">Ingresar ↗</Link></main>;
  if (!response.ok) return <main className="ticket-public"><Alert>No pudimos cargar la vista previa del evento.</Alert><Link className="public-back" href={backHref}>Volver a la edición</Link></main>;
  const event = await response.json() as PreviewEvent;
  const publicShape: PublicEvent = {
    id: event.id, venue_id: id, venue_slug: "", title: event.title, description: event.description,
    service_charge: event.service_charge,
    artists: event.artists.map(({ name }) => ({ name })), image: event.image,
    performances: event.performances.map((performance) => ({
      id: performance.id, starts_at: performance.starts_at,
      starts_at_local: performance.starts_at_local, venue_timezone: performance.venue_timezone,
      upcoming: performance.upcoming, availability: performance.availability,
    })),
  };
  return <EventShowcase event={publicShape} venueSlug="" preview={{
    backHref, manageBase: backHref, eventStatus: event.publication_status.state,
    performanceStatuses: Object.fromEntries(event.performances.map((performance) => [performance.id, performance.publication_status.state])),
  }} />;
}
