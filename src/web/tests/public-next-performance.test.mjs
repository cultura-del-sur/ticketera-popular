import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import * as publicOffers from "../lib/public-offers.ts";
import * as publicFormat from "../app/venues/public-format.ts";

const require = createRequire(import.meta.url);
function load(file, imports) {
  const source = readFileSync(path.resolve(file), "utf8");
  const javascript = ts.transpileModule(source, { compilerOptions: {
    jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
  } }).outputText;
  const exports = {};
  new Function("require", "exports", javascript)((name) => imports[name] ?? require(name), exports);
  return exports;
}

const performance = (id, startsAt, state, price = null) => ({
  id, starts_at: startsAt, starts_at_local: "2027-01-10T20:00", venue_timezone: "America/Argentina/Buenos_Aires",
  availability: { state, price, available_quantity: price ? 10 : 0, next_opens_at: null },
});
const past = performance("past", "2026-11-01T23:00:00Z", "closed");
const future = performance("future", "2027-01-10T23:00:00Z", "available", "10000.00");
const event = (id, performances, next, upcoming) => ({
  id, venue_id: "venue", venue_slug: "el-taller", title: `Evento ${id}`, description: "", service_charge: "0.00",
  artists: [], image: null, performances, next_performance_id: next, upcoming_performance_count: upcoming,
});

let lastHtml = "";
async function renderVenue(events) {
  const { default: VenuePage } = load("app/venues/[id]/page.tsx", {
    "next/link": { default: ({ href, children, ...props }) => React.createElement("a", { href, ...props }, children) },
    "next/navigation": { redirect: () => { throw new Error("unexpected redirect"); } },
    "@/components/ui/alert": { Alert: ({ children }) => React.createElement("div", { role: "alert" }, children) },
    "@/components/public-artwork": { PublicArtwork: () => null },
    "@/lib/api": { publicApiGet: async () => ({ status: 200, ok: true, json: async () => ({
      venue: { id: "venue", slug: "el-taller", name: "El Taller", timezone: "America/Argentina/Buenos_Aires" }, events,
    }) }) },
    "@/lib/public-offers": publicOffers,
    "./event-card": load("app/venues/[id]/event-card.tsx", {
      "@/lib/money": { money: (value) => `$ ${value}` },
      "next/link": { default: ({ href, children, ...props }) => React.createElement("a", { href, ...props }, children) },
      "@/components/public-artwork": { PublicArtwork: () => null },
      "@/lib/public-offers": publicOffers,
      "../public-format": publicFormat,
    }),
  });
  const html = renderToStaticMarkup(await VenuePage({ params: Promise.resolve({ id: "el-taller" }) }));
  lastHtml = html;
  const rows = html.split('<li class="public-event-card"').slice(1).map((row) => row.split("</li>")[0]);
  assert.equal(rows.length, events.length);
  return Object.fromEntries(events.map(({ id }) => [id, rows.find((row) => row.includes(`/venues/el-taller/events/${id}"`))]));
}

test("the venue grid card shows the upcoming performance and counts only upcoming ones", async () => {
  const { mixed } = await renderVenue([event("mixed", [past, future], "future", 1)]);
  assert.match(mixed, /1 función pública</);
  assert.match(mixed, /Próxima: .* 10 de ene .* 20:00 h/);
  assert.match(mixed, /Entradas disponibles/);
  assert.doesNotMatch(mixed, /Sin funciones próximas|Venta cerrada/);
});

test("grid cards without upcoming performances say so, with no counter or sale state", async () => {
  const rows = await renderVenue([event("onlyPast", [past], null, 0), event("empty", [], null, 0)]);
  for (const row of Object.values(rows)) {
    assert.match(row, /Sin funciones próximas/);
    assert.doesNotMatch(row, /función pública|funciones públicas|Próxima:|public-availability/);
  }
});

test("the hero button jumps to the agenda and the artwork is labelled as the next event", async () => {
  await renderVenue([event("first", [future], "future", 1), event("second", [past], null, 0)]);
  const hero = lastHtml.split("</header>")[0];
  assert.match(hero, /<a class="public-button public-button-accent" href="#cartelera">Explorar cartelera/);
  assert.match(hero, /<figcaption><a href="\/venues\/el-taller\/events\/first">.*Próximo.*Evento first/);
  assert.doesNotMatch(hero, /Explorar cartelera[^]*?events\/first[^]*?<\/a>\s*<\/div>/);
  assert.match(lastHtml, /<section id="cartelera"/);
});

test("nextPerformance resolves the backend id against the listed performances", () => {
  assert.equal(publicOffers.nextPerformance({ performances: [past, future], next_performance_id: "future" }), future);
  assert.equal(publicOffers.nextPerformance({ performances: [past], next_performance_id: null }), undefined);
});
