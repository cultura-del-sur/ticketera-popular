import assert from "node:assert/strict";
import test from "node:test";
import { eventFailure, eventInput, imageErrors } from "../app/workspace/venues/[id]/events/event-payload.ts";

// The event exactly as the edit page reads it from the preview endpoint and hands it to the form.
const fromPreview = {
  id: "1f2e3d4c-5b6a-4987-a6b5-c4d3e2f1a0b9", venue_id: "7b0c9c1e-2f3a-4d5e-8f90-1a2b3c4d5e6f",
  status: "draft", private: true, is_active: true,
  title: "Noche de música II", description: "Encuentro en El Taller",
  fee_kind: "fixed", fee_value: 25000, default_price_minor: 500000, max_tickets_per_order: 4,
  artists: [{ name: "Lula", email: "lula@example.com" }],
  images: [{ url: "https://example.com/cartel.jpg", alt: "Noche de música II" }],
  publication_status: { state: "draft", effective_at: null, effective_at_local: null, venue_timezone: "America/Argentina/Buenos_Aires" },
  performances: [{ id: "p1", starts_at_local: "2026-12-20T21:00", capacity: 80 }],
};

test("an edit sends only the editable fields, never the read-only keys the preview returns", () => {
  const body = JSON.parse(JSON.stringify(eventInput(fromPreview)));
  assert.deepEqual(body, {
    title: "Noche de música II", description: "Encuentro en El Taller",
    fee_kind: "fixed", fee_value: 25000, default_price_minor: 500000, max_tickets_per_order: 4,
    artists: [{ name: "Lula", email: "lula@example.com" }],
    images: [{ url: "https://example.com/cartel.jpg", alt: "Noche de música II" }],
    is_active: true,
  });
});

test("a new event sends no active flag and an empty default price stays null", () => {
  const body = JSON.parse(JSON.stringify(eventInput({
    title: "Nueva", description: "Algo", fee_kind: "fixed", fee_value: 0, default_price_minor: null,
    max_tickets_per_order: 1, artists: [{ name: "Lula", email: "" }], images: [],
  })));
  assert.equal("is_active" in body, false);
  assert.equal(body.default_price_minor, null);
});

test("API field errors stay on their fields and rows with the API's text", () => {
  const failure = eventFailure({ code: "invalid_request", message: "Revisá los campos indicados.", fields: {
    title: "Ingresá un título.", "artists.1.email": "Ingresá un correo válido.", "images.0.url": "Ingresá una URL de imagen válida.", max_tickets_per_order: "El máximo no puede superar la capacidad de una función.",
  } });
  assert.deepEqual(failure.fields, {
    title: "Ingresá un título.", "artists.1.email": "Ingresá un correo válido.", "images.0.url": "Ingresá una URL de imagen válida.", max_tickets_per_order: "El máximo no puede superar la capacidad de una función.",
  });
  assert.equal(failure.message, "Revisá los campos indicados.");
});

test("a rejection with no form field states its cause in the message", () => {
  const failure = eventFailure({ code: "invalid_request", message: "Revisá los campos indicados.", fields: { id: "Campo desconocido.", publication_status: "Campo desconocido.", title: "Ingresá un título." } });
  assert.deepEqual(failure.fields, { title: "Ingresá un título." });
  assert.notEqual(failure.message, "Revisá los campos indicados.");
  assert.match(failure.message, /«id»: Campo desconocido\./);
  assert.match(failure.message, /«publication_status»: Campo desconocido\./);
});

test("a body without a message falls back to a save failure, not a silent one", () => {
  assert.equal(eventFailure(null).message, "No pudimos guardar el evento.");
  assert.deepEqual(eventFailure({}).fields, {});
});

test("image errors name the line of the one-URL-per-line field", () => {
  assert.deepEqual(imageErrors({ "images.1.url": "Ingresá una URL de imagen válida.", title: "Ingresá un título." }), ["Línea 2: Ingresá una URL de imagen válida."]);
  assert.deepEqual(imageErrors({}), []);
});
