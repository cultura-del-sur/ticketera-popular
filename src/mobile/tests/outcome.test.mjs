import assert from "node:assert/strict";
import test from "node:test";
import { outcomeFromResponse, unconfirmedOutcome } from "../src/outcome.ts";

test("only an authoritative complete success response marks admitted", () => {
  assert.equal(outcomeFromResponse(200, { result: "admitted", human_code: "ABC23456", admitted_at: "2026-11-26T12:00:00Z" }).kind, "admitted");
  assert.equal(outcomeFromResponse(200, { result: "admitted" }).kind, "unconfirmed");
  assert.equal(outcomeFromResponse(500, { result: "admitted", human_code: "ABC23456", admitted_at: "2026-11-26T12:00:00Z" }).kind, "unconfirmed");
  assert.equal(outcomeFromResponse(200, { result: "unknown" }).kind, "unconfirmed");
});

test("duplicate evidence is distinct and errors never claim admission", () => {
  const duplicate = outcomeFromResponse(200, { result: "already_admitted", human_code: "ABC23456", admitted_at: "2026-11-26T12:00:00Z", buyer_name: "Javi", order_ticket_count: 2 });
  assert.equal(duplicate.kind, "duplicate");
  assert.equal(duplicate.buyerName, "Javi");
  assert.equal(outcomeFromResponse(200, { result: "already_admitted", human_code: "ABC23456", admitted_at: "2026-11-26T12:00:00Z" }).kind, "unconfirmed");
  for (const [code, kind] of [["pending_payment", "pending"], ["wrong_performance", "wrong_performance"], ["unknown_ticket", "invalid"], ["paper_mode", "invalid"]]) {
    assert.equal(outcomeFromResponse(409, { code }).kind, kind);
  }
  assert.equal(outcomeFromResponse(403, { code: "access_denied" }).kind, "access_denied");
});

test("offline, timeout and ambiguous network errors remain unconfirmed", () => {
  for (const reason of ["offline", "timeout", "network"]) {
    const result = unconfirmedOutcome(reason);
    assert.equal(result.kind, "unconfirmed");
    assert.match(result.title, /Sin confirmar/);
  }
});
