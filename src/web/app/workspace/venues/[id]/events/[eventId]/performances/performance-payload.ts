// Pure helpers for the performance save action. No Next.js imports, so `npm test` can load them.

export type PerformanceInput = { starts_at_local: string; sales_open_at_local: string | null; capacity: number; base_price: string };

export const PERFORMANCE_FIELDS = ["starts_at_local", "sales_open_at_local", "capacity", "base_price"] as const;

const GENERIC_MESSAGE = "No pudimos guardar la función.";

// The API returns read-only keys (id, status, publication_status…) and rejects them on write,
// so the request body carries only the editable fields.
export function performanceInput(value: PerformanceInput): PerformanceInput {
  return { starts_at_local: value.starts_at_local, sales_open_at_local: value.sales_open_at_local, capacity: value.capacity, base_price: value.base_price };
}

export type PerformanceFailure = { message: string; fields: Record<string, string> };

// Keeps errors of form fields on their fields and states every other rejected key in the message.
export function performanceFailure(data: unknown): PerformanceFailure {
  const body = data && typeof data === "object" ? data as { message?: unknown; fields?: unknown } : {};
  const message = typeof body.message === "string" && body.message ? body.message : GENERIC_MESSAGE;
  const fields: Record<string, string> = {};
  const other: string[] = [];
  if (body.fields && typeof body.fields === "object") {
    for (const [key, text] of Object.entries(body.fields as Record<string, unknown>)) {
      const detail = typeof text === "string" ? text : "Valor inválido.";
      if ((PERFORMANCE_FIELDS as readonly string[]).includes(key)) fields[key] = detail;
      else other.push(`«${key}»: ${detail}`);
    }
  }
  if (other.length === 0) return { message, fields };
  return { message: `${message} El servidor rechazó datos que este formulario no muestra: ${other.join("; ")}`, fields };
}
