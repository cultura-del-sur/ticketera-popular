import assert from "node:assert/strict";
import test from "node:test";
import {
  apiQuery, countText, formatEffective, formatStart, hasFilters, nextText, parseFilters, soldLabel, soldRatio,
  soldText, statusDate, statusLabel, webQuery,
} from "../app/workspace/venues/[id]/events/event-table-model.ts";

const TZ = "America/Argentina/Buenos_Aires";

test("URL slugs map to English API codes and back to the same URL", () => {
  const filters = parseFilters({ q: " gran ", estado: "publicado", periodo: "proximos" });
  assert.deepEqual(filters, { q: "gran", estado: "publicado", periodo: "proximos" });
  assert.equal(apiQuery(filters), "?q=gran&status=public&period=upcoming");
  assert.equal(webQuery(filters), "?q=gran&estado=publicado&periodo=proximos");
  assert.equal(apiQuery(parseFilters({ estado: "borrador", periodo: "pasados" })), "?status=draft&period=past");
  assert.equal(apiQuery(parseFilters({ estado: "programado" })), "?status=scheduled");
  assert.equal(apiQuery(parseFilters({ estado: "despublicado" })), "?status=hidden");
  assert.ok(hasFilters(filters));
});

test("the old «oculto» slug from saved links reads as «despublicado»", () => {
  const filters = parseFilters(new URLSearchParams("estado=oculto"));
  assert.equal(filters.estado, "despublicado");
  assert.equal(apiQuery(filters), "?status=hidden");
  assert.equal(webQuery(filters), "?estado=despublicado");
});

test("unknown or missing values read as «Todos» and send no API param", () => {
  const filters = parseFilters({ estado: "xyz", periodo: "soon", q: ["", "otro"] });
  assert.deepEqual(filters, { q: "", estado: "", periodo: "" });
  assert.equal(apiQuery(filters), "");
  assert.equal(webQuery(filters), "");
  assert.equal(hasFilters(filters), false);
  assert.deepEqual(parseFilters({ estado: "toString" }).estado, "");
  assert.deepEqual(parseFilters(new URLSearchParams("estado=despublicado")).estado, "despublicado");
});

test("dates read in the venue's time zone", () => {
  assert.equal(formatStart("2026-12-04T23:00:00Z", TZ), "Vie 4 dic · 20:00");
  assert.equal(formatEffective("2026-12-01T13:00:00Z", TZ), "1 dic, 10:00");
  assert.equal(formatStart("2026-12-04T23:00:00Z", "UTC"), "Vie 4 dic · 23:00");
});

test("the next-performance cell covers upcoming, past and no performances", () => {
  assert.equal(nextText({ next_starts_at: "2026-12-04T23:00:00Z", last_starts_at: "2026-12-10T23:00:00Z", performance_count: 2 }, TZ), "Vie 4 dic · 20:00");
  assert.equal(nextText({ next_starts_at: null, last_starts_at: "2025-11-14T23:00:00Z", performance_count: 3 }, TZ), "Sin próximas · última vie 14 nov");
  assert.equal(nextText({ next_starts_at: null, last_starts_at: null, performance_count: 0 }, TZ), "Sin funciones");
});

test("status labels and the scheduled date", () => {
  assert.equal(statusLabel("draft"), "Borrador privado");
  assert.equal(statusLabel("scheduled"), "Programado");
  assert.equal(statusLabel("public"), "Publicado");
  assert.equal(statusLabel("hidden"), "Despublicado");
  assert.equal(statusDate({ publication_status: { state: "scheduled", effective_at: "2026-12-01T13:00:00Z" } }, TZ), "1 dic, 10:00");
  assert.equal(statusDate({ publication_status: { state: "public", effective_at: "2026-11-01T13:00:00Z" } }, TZ), "");
});

test("sold reads as figures over capacity with a full accessible name", () => {
  assert.equal(soldText({ sold: 128, capacity: 200 }), "128 / 200");
  assert.equal(soldLabel({ sold: 128, capacity: 200 }), "128 entradas vendidas de 200");
  assert.equal(soldLabel({ sold: 1, capacity: 10 }), "1 entrada vendida de 10");
  assert.equal(soldText({ sold: 0, capacity: 0 }), "0 / 0");
  assert.equal(soldRatio({ sold: 128, capacity: 200 }), 0.64);
  assert.equal(soldRatio({ sold: 0, capacity: 0 }), 0);
  assert.equal(soldRatio({ sold: 230, capacity: 200 }), 1);
});

test("result count", () => {
  assert.equal(countText(12, 12, false), "12 eventos");
  assert.equal(countText(1, 1, false), "1 evento");
  assert.equal(countText(3, 12, true), "3 de 12 eventos");
  assert.equal(countText(0, 12, true), "0 de 12 eventos");
});
