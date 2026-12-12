import assert from "node:assert/strict";
import test from "node:test";
import { nextPerformance } from "../lib/public-offers.ts";

const performance = (id, startsAt, state) => ({
  id, starts_at: startsAt, starts_at_local: startsAt.slice(0, 16), venue_timezone: "America/Argentina/Buenos_Aires",
  availability: { state, price: null, available_quantity: 0, next_opens_at: null },
});
const past = performance("past", "2026-11-01T23:00:00Z", "closed");
const future = performance("future", "2027-01-10T23:00:00Z", "available");

test("the venue grid shows the backend's next performance, not the first listed one", () => {
  assert.equal(nextPerformance({ performances: [past, future], next_performance_id: "future" }), future);
});

test("an event whose public performances all passed has no next performance", () => {
  assert.equal(nextPerformance({ performances: [past], next_performance_id: null }), undefined);
  assert.equal(nextPerformance({ performances: [], next_performance_id: null }), undefined);
});
