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
const source = readFileSync(path.resolve("components/event-showcase.tsx"), "utf8");
const javascript = ts.transpileModule(source, { compilerOptions: {
  jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
} }).outputText;
const exports = {};
new Function("require", "exports", javascript)((name) => ({
  "@/lib/money": { money: (value) => `$ ${value}` },
  "next/link": { default: ({ href, children, ...props }) => React.createElement("a", { href, ...props }, children) },
  "@/components/ui/alert": { Alert: ({ children }) => React.createElement("div", { role: "alert" }, children) },
  "@/components/public-artwork": { PublicArtwork: () => null },
  "@/lib/public-offers": publicOffers,
  "@/app/venues/public-format": publicFormat,
})[name] ?? require(name), exports);
const { EventShowcase } = exports;

const performance = (id, startsAt, upcoming, state = upcoming ? "available" : "closed") => ({
  id, starts_at: startsAt, starts_at_local: startsAt.slice(0, 16), venue_timezone: "America/Argentina/Buenos_Aires",
  upcoming, availability: { state, price: upcoming ? "10000.00" : null, available_quantity: upcoming ? 10 : 0, next_opens_at: null },
});
const past1 = performance("past-1", "2026-10-01T23:00:00Z", false);
const past2 = performance("past-2", "2026-11-01T23:00:00Z", false);
const future = performance("future", "2027-01-10T23:00:00Z", true);
const event = (performances) => ({
  id: "e", venue_id: "v", venue_slug: "el-taller", title: "Evento", description: "", service_charge: "0.00",
  artists: [], image: null, performances,
});
const render = (performances, preview) => renderToStaticMarkup(React.createElement(EventShowcase, { event: event(performances), venueSlug: "el-taller", preview }));
const link = (id) => `/performances/${id}"`;
const pastBlock = (html) => html.match(/<details[^>]*>.*?<\/details>/s)?.[0] ?? "";

test("the detail lists upcoming performances and folds past ones behind a toggle", () => {
  const html = render([past1, past2, future]);
  const past = pastBlock(html);
  const outside = html.replace(past, "");
  assert.ok(outside.includes(link("future")));
  assert.ok(!outside.includes(link("past-1")) && !outside.includes(link("past-2")));
  assert.match(past, /<summary>Ver funciones pasadas \(2\)<\/summary>/);
  assert.ok(past.includes(link("past-1")) && past.includes(link("past-2")));
  assert.doesNotMatch(past, /<details[^>]* open/);
  assert.ok(!html.includes("Sin funciones próximas"));
});

test("only upcoming performances means no toggle", () => {
  const html = render([future]);
  assert.equal(pastBlock(html), "");
  assert.ok(html.includes(link("future")));
});

test("only past performances say there are none upcoming and keep the toggle", () => {
  const html = render([past1]);
  assert.ok(html.includes("Sin funciones próximas"));
  assert.match(pastBlock(html), /Ver funciones pasadas \(1\)/);
});

test("an event without performances keeps its empty message and no toggle", () => {
  const html = render([]);
  assert.ok(html.includes("Este evento todavía no tiene funciones públicas."));
  assert.equal(pastBlock(html), "");
  assert.ok(!html.includes("Sin funciones próximas"));
});

test("the private preview folds past performances the same way", () => {
  const html = render([past1, future], {
    backHref: "/back", manageBase: "/manage", eventStatus: "draft",
    performanceStatuses: { "past-1": "public", future: "draft" },
  });
  const past = pastBlock(html);
  assert.ok(past.includes("/manage/performances/past-1\""));
  assert.ok(html.replace(past, "").includes("/manage/performances/future\""));
});
