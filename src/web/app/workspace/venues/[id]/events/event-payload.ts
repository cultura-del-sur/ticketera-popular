// Pure helpers for the event save action. No Next.js imports, so `npm test` can load them.

export type EventInput = {
  title: string;
  description: string;
  fee_kind: "fixed" | "percent";
  fee_value: number;
  default_price_minor: number | null;
  max_tickets_per_order: number;
  artists: { name: string; email: string }[];
  images: { url: string; alt: string }[];
  is_active?: boolean;
};

const GENERIC_MESSAGE = "No pudimos guardar el evento.";

const TOP_LEVEL_FIELDS = ["title", "description", "fee_kind", "fee_value", "default_price_minor", "max_tickets_per_order", "is_active", "artists", "images"];
const ROW_FIELD = /^(artists\.\d+(\.(name|email))?|images\.\d+(\.(url|alt))?)$/;

// True when the editor shows this API error key on a field or a row.
export function isEventFormField(key: string): boolean {
  return TOP_LEVEL_FIELDS.includes(key) || ROW_FIELD.test(key);
}

// The edit page reads the event from the preview endpoint, which adds read-only keys
// (id, status, venue_id, private, performances, publication_status…) that the API rejects on write,
// so the request body carries only the editable fields.
export function eventInput(value: EventInput): EventInput {
  const body: EventInput = {
    title: value.title,
    description: value.description,
    fee_kind: value.fee_kind,
    fee_value: value.fee_value,
    default_price_minor: value.default_price_minor,
    max_tickets_per_order: value.max_tickets_per_order,
    artists: value.artists.map((artist) => ({ name: artist.name, email: artist.email })),
    images: value.images.map((image) => ({ url: image.url, alt: image.alt })),
  };
  if (typeof value.is_active === "boolean") body.is_active = value.is_active;
  return body;
}

export type EventFailure = { message: string; fields: Record<string, string> };

// Keeps errors of form fields on their fields and states every other rejected key in the message.
export function eventFailure(data: unknown): EventFailure {
  const body = data && typeof data === "object" ? data as { message?: unknown; fields?: unknown } : {};
  const message = typeof body.message === "string" && body.message ? body.message : GENERIC_MESSAGE;
  const fields: Record<string, string> = {};
  const other: string[] = [];
  if (body.fields && typeof body.fields === "object") {
    for (const [key, text] of Object.entries(body.fields as Record<string, unknown>)) {
      const detail = typeof text === "string" ? text : "Valor inválido.";
      if (isEventFormField(key)) fields[key] = detail;
      else other.push(`«${key}»: ${detail}`);
    }
  }
  if (other.length === 0) return { message, fields };
  return { message: `${message} El servidor rechazó datos que este formulario no muestra: ${other.join("; ")}`, fields };
}

// Image errors as one line each, numbered like the editor's one-URL-per-line field.
export function imageErrors(fields: Record<string, string>): string[] {
  const lines: string[] = [];
  if (fields.images) lines.push(fields.images);
  const rows = new Map<number, string[]>();
  for (const [key, text] of Object.entries(fields)) {
    const match = /^images\.(\d+)(?:\.(url|alt))?$/.exec(key);
    if (!match) continue;
    const index = Number(match[1]);
    rows.set(index, [...(rows.get(index) ?? []), text]);
  }
  for (const index of [...rows.keys()].sort((a, b) => a - b)) lines.push(`Línea ${index + 1}: ${rows.get(index)!.join(" ")}`);
  return lines;
}
