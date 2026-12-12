import Link from "next/link";
import type { ReactNode } from "react";
import { Alert } from "@/components/ui/alert";
import { apiGet, type WorkspaceState } from "@/lib/api";
import { roleText } from "@/app/workspace/roles";
import { EventFilterArea } from "./event-filters";
import { EventTable } from "./event-table";
import { apiQuery, countText, hasFilters, parseFilters, webQuery, type EventRow } from "./event-table-model";

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

const FALLBACK_TIMEZONE = "America/Argentina/Buenos_Aires";

function Shell({ id, context, children }: { id: string; context: string; children: ReactNode }) {
  return <main className="workspace-events-page event-table-page mx-auto space-y-6">
    <Link href={`/workspace/venues/${id}`} className="underline">← Volver al espacio</Link>
    <header className="flex flex-wrap items-end justify-between gap-5">
      <div>{context && <p className="workspace-eyebrow">{context}</p>}<h1>Eventos<span className="workspace-title-accent">.</span></h1></div>
      <Link className="workspace-create-link" href={`/workspace/venues/${id}/events/new`}>Crear evento</Link>
    </header>
    {children}
  </main>;
}

export default async function EventsPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: SearchParams }) {
  const { id } = await params;
  const filters = parseFilters(await searchParams);
  const [response, workspaceResponse] = await Promise.all([
    apiGet(`/venues/${encodeURIComponent(id)}/events/${apiQuery(filters)}`),
    apiGet("/workspace/"),
  ]);
  if (!response || response.status === 403 || response.status === 401) {
    return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No tenés acceso a estos eventos.</Alert><Link href="/workspace" className="underline">Mis espacios</Link></main>;
  }

  const workspace = workspaceResponse?.ok ? await workspaceResponse.json().catch(() => null) as WorkspaceState | null : null;
  const venue = workspace?.venues.find((item) => item.id === id) ?? (workspace?.activeVenue?.id === id ? workspace.activeVenue : null);
  const roles = venue ? roleText(venue.roles) : "";
  const context = venue ? [venue.name, roles].filter(Boolean).join(" · ") : "";
  const timeZone = venue?.timezone || FALLBACK_TIMEZONE;
  const filtered = hasFilters(filters);

  if (response.status === 400) {
    const body = await response.json().catch(() => null) as { fields?: Record<string, string> } | null;
    const messages = Object.values(body?.fields ?? {});
    return <Shell id={id} context={context}>
      <EventFilterArea filters={filters}><Alert>Revisá los filtros.{messages.length > 0 && <> {messages.join(" ")}</>}</Alert></EventFilterArea>
    </Shell>;
  }
  if (!response.ok) {
    return <Shell id={id} context={context}>
      <EventFilterArea filters={filters}><Alert>No pudimos cargar los eventos. <Link className="underline" href={`/workspace/venues/${id}/events${webQuery(filters)}`}>Reintentar</Link></Alert></EventFilterArea>
    </Shell>;
  }

  const rows = await response.json() as EventRow[];
  const header = Number.parseInt(response.headers.get("X-Total-Count") ?? "", 10);
  const total = Number.isFinite(header) ? header : rows.length;

  if (total === 0) {
    return <Shell id={id} context={context}>
      <div className="event-table-empty"><p>Todavía no hay eventos en este espacio.</p><Link className="workspace-create-link" href={`/workspace/venues/${id}/events/new`}>Crear evento</Link></div>
    </Shell>;
  }

  return <Shell id={id} context={context}>
    <EventFilterArea filters={filters}>
      <p className="event-table-count" role="status">{countText(rows.length, total, filtered)}</p>
      {rows.length === 0
        ? <div className="event-table-empty"><p>Ningún evento coincide con estos filtros.</p><Link className="event-filters-clear" href={`/workspace/venues/${id}/events`}>Limpiar filtros</Link></div>
        : <EventTable rows={rows} venueId={id} venueName={venue?.name ?? ""} timeZone={timeZone} />}
    </EventFilterArea>
  </Shell>;
}
