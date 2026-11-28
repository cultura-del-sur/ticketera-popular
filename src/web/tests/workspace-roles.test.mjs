import assert from "node:assert/strict";
import test from "node:test";
import { roleLabels, roleText } from "../app/workspace/roles.ts";

test("each role code reads as its Spanish label, in the order the API sends", () => {
  assert.deepEqual(roleLabels(["venue_admin", "artist", "door"]), ["Administración del espacio", "Artista", "Puerta"]);
  assert.equal(roleText(["venue_admin", "door"]), "Administración del espacio · Puerta");
});

test("a superuser reads «Superadmin»", () => {
  assert.equal(roleText(["superadmin"]), "Superadmin");
});

test("unknown or missing roles never render a raw code", () => {
  assert.deepEqual(roleLabels(["owner", "door"]), ["Puerta"]);
  assert.deepEqual(roleLabels(["constructor", "toString", "hasOwnProperty"]), []);
  assert.equal(roleText(undefined), "");
  assert.equal(roleText([]), "");
});
