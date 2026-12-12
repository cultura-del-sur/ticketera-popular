import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";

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

const Link = ({ href, children, ...props }) => React.createElement("a", { href, ...props }, children);
const publicOffers = load("lib/public-offers.ts", {});
const publicFormat = load("app/venues/public-format.ts", {});
const PublicEventImage = ({ url, alt }) => React.createElement("img", { src: url, alt });
const artwork = load("components/public-artwork.tsx", { "@/components/public-event-image": { PublicEventImage } });
const card = load("app/venues/[id]/event-card.tsx", {
  "next/link": { default: Link },
  "@/components/public-artwork": artwork,
  "@/lib/money": { money: (value) => `$ ${value}` },
  "@/lib/public-offers": publicOffers,
  "../public-format": publicFormat,
});

function performance(id, startsAt, local, state = "available", price = "5000.00") {
  return {
    id, starts_at: startsAt, starts_at_local: local, venue_timezone: "America/Argentina/Buenos_Aires",
    availability: { state, price, available_quantity: 10, next_opens_at: null },
  };
}
function event(id, title, overrides = {}) {
  return {
    id, venue_id: "v", venue_slug: "el-taller", title, description: "Descripción", service_charge: "0.00",
    artists: [], image: null, performances: [], next_performance_id: null, upcoming_performance_count: 0, ...overrides,
  };
}

function renderVenue(events) {
  const { default: VenuePage } = load("app/venues/[id]/page.tsx", {
    "next/link": { default: Link },
    "next/navigation": { redirect: () => { throw new Error("unexpected redirect"); } },
    "@/components/ui/alert": { Alert: "aside" },
    "@/components/public-artwork": artwork,
    "@/lib/api": { publicApiGet: async () => ({
      ok: true, status: 200,
      json: async () => ({ venue: { id: "v", slug: "el-taller", name: "El Taller", timezone: "America/Argentina/Buenos_Aires" }, events }),
    }) },
    "@/lib/public-offers": publicOffers,
    "./event-card": card,
  });
  return VenuePage({ params: Promise.resolve({ id: "el-taller" }) }).then((page) => renderToStaticMarkup(page));
}

test("card shows uploaded image, title, next performance, availability and link", () => {
  const html = renderToStaticMarkup(React.createElement(card.PublicEventCard, {
    venueSlug: "el-taller",
    event: event("e1", "Gran Concierto", {
      image: { url: "/media/events/cartel.png", alt: "Cartel del concierto" },
      performances: [
        performance("p1", "2026-12-18T23:30:00Z", "2026-12-18T20:30:00"),
        performance("p2", "2026-12-19T23:30:00Z", "2026-12-19T20:30:00"),
      ],
      next_performance_id: "p1", upcoming_performance_count: 2,
    }),
  }));
  assert.match(html, /<li class="public-event-card">/);
  assert.match(html, /class="public-event-card-image"><img src="\/media\/events\/cartel.png" alt="Cartel del concierto"\/>/);
  assert.match(html, /<h3 id="public-event-e1">Gran Concierto<\/h3>/);
  assert.match(html, /Próxima: viernes 18 de dic · 20:30 h/);
  assert.match(html, /2 funciones públicas/);
  assert.match(html, /Entradas disponibles/);
  assert.match(html, /Desde \$ 5000.00/);
  assert.match(html, /href="\/venues\/el-taller\/events\/e1"/);
  assert.doesNotMatch(html, /Descripción/);
});

function renderCard(overrides) {
  return renderToStaticMarkup(React.createElement(card.PublicEventCard, {
    venueSlug: "el-taller", event: event("e2", "Taller de Títeres", overrides),
  }));
}
const past = performance("past", "2026-11-01T23:00:00Z", "2026-11-01T20:00:00", "closed", null);
const future = performance("future", "2027-01-10T23:00:00Z", "2027-01-10T20:00:00", "available", "10000.00");

test("card with a past and a future performance shows the future one and counts only it", () => {
  const html = renderCard({ performances: [past, future], next_performance_id: "future", upcoming_performance_count: 1 });
  assert.match(html, /Próxima: domingo 10 de ene · 20:00 h/);
  assert.match(html, /1 función pública</);
  assert.match(html, /Entradas disponibles/);
  assert.match(html, /Desde \$ 10000.00/);
  assert.doesNotMatch(html, /Sin funciones próximas|Venta cerrada|01 de nov/);
});

test("card with only past performances says so, with no counter, sale state or price", () => {
  const html = renderCard({ performances: [past], next_performance_id: null, upcoming_performance_count: 0 });
  assert.match(html, /Sin funciones próximas/);
  assert.doesNotMatch(html, /Próxima:|función pública|funciones públicas|public-availability|Venta cerrada|Desde/);
});

test("card without performances or image shows the fallback poster and no upcoming performance", () => {
  const html = renderCard({});
  assert.match(html, /class="public-event-card-image"><div class="public-artwork-fallback" aria-hidden="true">/);
  assert.match(html, /<strong>Taller de Títeres<\/strong>/);
  assert.match(html, /Sin funciones próximas/);
  assert.doesNotMatch(html, /public-event-card-count|public-availability/);
  assert.match(html, /href="\/venues\/el-taller\/events\/e2"/);
});

test("venue page renders events as a grid of cards in the order the API returns", async () => {
  const html = await renderVenue([
    event("b", "Segundo en la API", {
      performances: [performance("p", "2026-12-20T23:00:00Z", "2026-12-20T20:00:00", "not_yet_open", null)],
      next_performance_id: "p", upcoming_performance_count: 1,
    }),
    event("a", "Primero alfabético"),
    event("c", "Tercero"),
  ]);
  assert.match(html, /<ul class="public-event-grid">/);
  assert.equal(html.match(/<li class="public-event-card">/g).length, 3);
  const titles = [...html.matchAll(/<h3 id="public-event-[^"]+">([^<]+)<\/h3>/g)].map((match) => match[1]);
  assert.deepEqual(titles, ["Segundo en la API", "Primero alfabético", "Tercero"]);
  assert.match(html, /Aún no está a la venta/);
  assert.match(html, /1 función pública</);
  assert.doesNotMatch(html, /public-event-row/);
});

test("venue page without events keeps the empty message", async () => {
  const html = await renderVenue([]);
  assert.match(html, /Este espacio todavía no tiene eventos publicados/);
  assert.doesNotMatch(html, /public-event-grid/);
});

test("grid columns collapse to one on narrow phones and grow to at most three", () => {
  const css = readFileSync(path.resolve("app/venues/public.css"), "utf8");
  const rule = css.match(/\.public-event-grid \{([^}]*)\}/)[1];
  // min(100%, …) gives one column on phones; the third of the row (minus two gaps) caps it at three.
  assert.match(rule, /grid-template-columns: repeat\(auto-fill, minmax\(min\(100%, max\(280px, \(100% - 2 \* var\(--grid-gap\)\) \/ 3\)\), 1fr\)\)/);
  assert.match(rule, /gap: var\(--grid-gap\)/);
});
