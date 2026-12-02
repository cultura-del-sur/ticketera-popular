import assert from "node:assert/strict";
import test from "node:test";
import { performanceFailure, performanceInput } from "../app/workspace/venues/[id]/events/[eventId]/performances/performance-payload.ts";

// The performance exactly as the edit page reads it from the API and hands it to the form.
const fromApi = {
  id: "7b0c9c1e-2f3a-4d5e-8f90-1a2b3c4d5e6f", event_id: "1f2e3d4c-5b6a-4987-a6b5-c4d3e2f1a0b9",
  starts_at: "2026-12-21T00:00:00Z", starts_at_local: "2026-12-20T21:00", venue_timezone: "America/Argentina/Buenos_Aires",
  sales_open_at: "2026-12-19T21:00:00Z", sales_open_at_local: "2026-12-19T18:00",
  capacity: 90, base_price: "5000.00", status: "draft",
  publication_status: { state: "draft", effective_at: null, effective_at_local: null, venue_timezone: "America/Argentina/Buenos_Aires" },
};

test("an edit sends only the editable fields, never the read-only keys the API returns", () => {
  const body = JSON.parse(JSON.stringify(performanceInput(fromApi)));
  assert.deepEqual(body, { starts_at_local: "2026-12-20T21:00", sales_open_at_local: "2026-12-19T18:00", capacity: 90, base_price: "5000.00" });
});

test("an API field error stays on its form field with the API's text", () => {
  const failure = performanceFailure({ code: "invalid_request", message: "Revisá los campos indicados.", fields: { capacity: "Ingresá una capacidad positiva." } });
  assert.deepEqual(failure.fields, { capacity: "Ingresá una capacidad positiva." });
  assert.equal(failure.message, "Revisá los campos indicados.");
});

test("a rejection with no form field states its cause in the message", () => {
  const failure = performanceFailure({ code: "invalid_request", message: "Revisá los campos indicados.", fields: { id: "Campo desconocido.", capacity: "Ingresá una capacidad positiva." } });
  assert.deepEqual(failure.fields, { capacity: "Ingresá una capacidad positiva." });
  assert.notEqual(failure.message, "Revisá los campos indicados.");
  assert.match(failure.message, /«id»: Campo desconocido\./);
});

test("a body without a message falls back to a save failure, not a silent one", () => {
  assert.equal(performanceFailure(null).message, "No pudimos guardar la función.");
  assert.deepEqual(performanceFailure({}).fields, {});
});
