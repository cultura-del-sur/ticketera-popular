// Pure helpers for the venue's event table (story 6.12). No imports, so node tests load it directly.

export type PublicationState = "draft" | "scheduled" | "public" | "hidden";

/** One row of `GET /venues/<id>/events/`: the event plus its table summary. */
export type EventRow = {
  id: string;
  title: string;
  is_active: boolean;
  status: PublicationState;
  publication_status: { state: PublicationState; effective_at: string | null };
  performance_count: number;
  next_starts_at: string | null;
  last_starts_at: string | null;
  period: "upcoming" | "past";
  sold: number;
  capacity: number;
};

/** Filters as the web URL carries them, in Spanish slugs; "" means «Todos». */
export type TableFilters = { q: string; estado: string; periodo: string };

export const STATUS_SLUGS: Record<string, PublicationState> = {
  borrador: "draft", programado: "scheduled", publicado: "public", despublicado: "hidden",
};
/** Old `estado` slugs kept so saved links still filter. */
const STATUS_ALIASES: Record<string, string> = { oculto: "despublicado" };
export const PERIOD_SLUGS: Record<string, "upcoming" | "past"> = { proximos: "upcoming", pasados: "past" };

export const STATUS_LABELS: Record<PublicationState, string> = {
  draft: "Borrador privado", scheduled: "Programado", public: "Publicado", hidden: "Despublicado",
};

export const STATUS_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: "", label: "Todos" },
  { value: "borrador", label: "Borrador privado" },
  { value: "programado", label: "Programado" },
  { value: "publicado", label: "Publicado" },
  { value: "despublicado", label: "Despublicado" },
];
export const PERIOD_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: "", label: "Todos" },
  { value: "proximos", label: "Próximos" },
  { value: "pasados", label: "Pasados" },
];

type Params = Record<string, string | string[] | undefined> | URLSearchParams;

function first(params: Params, name: string): string {
  const value = params instanceof URLSearchParams ? params.get(name) : params[name];
  const text = Array.isArray(value) ? value[0] : value;
  return typeof text === "string" ? text : "";
}

/** Read the URL filters; unknown `estado` or `periodo` values read as «Todos». */
export function parseFilters(params: Params): TableFilters {
  const raw = first(params, "estado");
  const estado = Object.hasOwn(STATUS_ALIASES, raw) ? STATUS_ALIASES[raw] : raw;
  const periodo = first(params, "periodo");
  return {
    q: first(params, "q").trim(),
    estado: Object.hasOwn(STATUS_SLUGS, estado) ? estado : "",
    periodo: Object.hasOwn(PERIOD_SLUGS, periodo) ? periodo : "",
  };
}

export function hasFilters(filters: TableFilters): boolean {
  return Boolean(filters.q || filters.estado || filters.periodo);
}

function queryString(entries: Array<[string, string]>): string {
  const query = new URLSearchParams(entries.filter(([, value]) => value)).toString();
  return query ? `?${query}` : "";
}

/** The web URL query, e.g. «?estado=publicado&periodo=proximos». */
export function webQuery(filters: TableFilters): string {
  return queryString([["q", filters.q], ["estado", filters.estado], ["periodo", filters.periodo]]);
}

/** The API query in English codes, e.g. «?status=public&period=upcoming». */
export function apiQuery(filters: TableFilters): string {
  return queryString([
    ["q", filters.q],
    ["status", Object.hasOwn(STATUS_SLUGS, filters.estado) ? STATUS_SLUGS[filters.estado] : ""],
    ["period", Object.hasOwn(PERIOD_SLUGS, filters.periodo) ? PERIOD_SLUGS[filters.periodo] : ""],
  ]);
}

function parts(iso: string, timeZone: string) {
  const values: Record<string, string> = {};
  for (const part of new Intl.DateTimeFormat("es-AR", {
    timeZone, weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date(iso))) values[part.type] = part.value.replace(/\.$/, "");
  return values;
}

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** «Vie 4 dic · 20:00» in the venue's time zone. */
export function formatStart(iso: string, timeZone: string): string {
  const p = parts(iso, timeZone);
  return `${capitalize(p.weekday)} ${p.day} ${p.month} · ${p.hour}:${p.minute}`;
}

/** «vie 14 nov», for the last performance of a past event. */
export function formatDay(iso: string, timeZone: string): string {
  const p = parts(iso, timeZone);
  return `${p.weekday} ${p.day} ${p.month}`;
}

/** «1 dic, 10:00», for a scheduled publication. */
export function formatEffective(iso: string, timeZone: string): string {
  const p = parts(iso, timeZone);
  return `${p.day} ${p.month}, ${p.hour}:${p.minute}`;
}

/** The «Próxima función» cell. */
export function nextText(row: Pick<EventRow, "next_starts_at" | "last_starts_at" | "performance_count">, timeZone: string): string {
  if (row.next_starts_at) return formatStart(row.next_starts_at, timeZone);
  if (row.performance_count === 0 || !row.last_starts_at) return "Sin funciones";
  return `Sin próximas · última ${formatDay(row.last_starts_at, timeZone)}`;
}

export function statusLabel(state: string): string {
  return Object.hasOwn(STATUS_LABELS, state) ? STATUS_LABELS[state as PublicationState] : "Borrador privado";
}

/** The date after a scheduled status, e.g. «1 dic, 10:00»; empty otherwise. */
export function statusDate(row: Pick<EventRow, "publication_status">, timeZone: string): string {
  const { state, effective_at } = row.publication_status;
  return state === "scheduled" && effective_at ? formatEffective(effective_at, timeZone) : "";
}

export function soldText(row: Pick<EventRow, "sold" | "capacity">): string {
  return `${row.sold} / ${row.capacity}`;
}

export function soldLabel(row: Pick<EventRow, "sold" | "capacity">): string {
  return `${row.sold} ${row.sold === 1 ? "entrada vendida" : "entradas vendidas"} de ${row.capacity}`;
}

/** Sold over capacity in 0..1, for the decorative bar. */
export function soldRatio(row: Pick<EventRow, "sold" | "capacity">): number {
  if (row.capacity <= 0) return 0;
  return Math.min(1, Math.max(0, row.sold / row.capacity));
}

/** «12 eventos», or with filters «3 de 12 eventos». */
export function countText(shown: number, total: number, filtered: boolean): string {
  const noun = total === 1 ? "evento" : "eventos";
  return filtered ? `${shown} de ${total} ${noun}` : `${total} ${noun}`;
}
