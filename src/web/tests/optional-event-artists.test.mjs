import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import test from "node:test";
import ts from "typescript";
import { eventInput } from "../app/workspace/venues/[id]/events/event-payload.ts";
import * as artistRows from "../app/workspace/venues/[id]/events/artist-rows.ts";

const require = createRequire(import.meta.url);
const source = readFileSync("app/workspace/venues/[id]/events/event-form.tsx", "utf8");
const javascript = ts.transpileModule(source, { compilerOptions: {
  jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
} }).outputText;

function harness(initial) {
  const values = [];
  let cursor = 0;
  const calls = [];
  let result = { ok: true, id: "event-1" };
  const exports = {};
  new Function("require", "exports", javascript)((name) => ({
    react: { useState(defaultValue) {
      const index = cursor++;
      if (!(index in values)) values[index] = typeof defaultValue === "function" ? defaultValue() : defaultValue;
      return [values[index], (next) => { values[index] = typeof next === "function" ? next(values[index]) : next; }];
    }, useRef(defaultValue) {
      const index = cursor++;
      if (!(index in values)) values[index] = { current: defaultValue };
      return values[index];
    } },
    "react/jsx-runtime": require("react/jsx-runtime"),
    "next/navigation": { useRouter: () => ({ push() {}, refresh() {} }) },
    "@/lib/money": { moneyInput: (v) => v, parseMoneyInput: (v) => v },
    "@/components/ui/alert": { Alert: "aside" },
    "@/components/ui/button": { Button: "button" },
    "./actions": { saveEvent: async (...args) => { calls.push(args); return result; } },
    "./event-payload": { eventInput },
    "./event-image-form": { EventImageForm: "div" },
    "./artist-rows": artistRows,
  })[name] ?? require(name), exports);
  return {
    render() { cursor = 0; return exports.EventForm({ venueId: "venue-1", initial, defaultServiceCharge: "0.00" }); },
    calls, fail(fields) { result = { ok: false, message: "Revisá", fields }; },
  };
}

function find(root, predicate) {
  const result = [];
  function visit(node) {
    if (Array.isArray(node)) return node.forEach(visit);
    if (!node || typeof node !== "object") return;
    if (predicate(node)) result.push(node);
    visit(node.props?.children);
  }
  visit(root);
  return result;
}
const inputs = (tree) => find(tree, (node) => node.type === "input");
const form = (tree) => find(tree, (node) => node.type === "form")[0];
const add = (tree) => find(tree, (node) => node.type === "button" && node.props.children === "Agregar artista")[0];

test("new event has no artist row and sends artists: []", async () => {
  const ui = harness();
  const tree = ui.render();
  assert.equal(inputs(tree).filter((input) => input.props.type === "email").length, 0);
  assert.ok(add(tree));
  await form(tree).props.onSubmit({ preventDefault() {} });
  assert.deepEqual(ui.calls[0][1].artists, []);
});

test("added row keeps name validation and optional email", async () => {
  const ui = harness();
  add(ui.render()).props.onClick();
  let tree = ui.render();
  assert.equal(inputs(tree).filter((input) => input.props.type === "email").length, 1);
  ui.fail({ "artists.0.name": "Ingresá un nombre." });
  await form(tree).props.onSubmit({ preventDefault() {} });
  tree = ui.render();
  assert.equal(inputs(tree).find((input) => input.props["aria-describedby"] === "artists-0-name-error").props["aria-invalid"], true);
  inputs(tree).find((input) => input.props["aria-describedby"] === "artists-0-name-error").props.onChange({ target: { value: "Lula" } });
  await form(ui.render()).props.onSubmit({ preventDefault() {} });
  assert.deepEqual(ui.calls.at(-1)[1].artists, [{ name: "Lula", email: "" }]);
});

test("editor opens an artistless event and adds an artist later", async () => {
  const ui = harness({ id: "event-1", title: "Noche", description: "Descripción", service_charge: "0.00",
    default_price: null, artists: [], status: "draft", publication_status: { state: "draft" }, image: null });
  assert.equal(inputs(ui.render()).filter((input) => input.props.type === "email").length, 0);
  add(ui.render()).props.onClick();
  const tree = ui.render();
  inputs(tree).find((input) => input.props["aria-invalid"] === false && input.props.value === "" && !input.props.type).props.onChange({ target: { value: "Banda Sur" } });
  await form(ui.render()).props.onSubmit({ preventDefault() {} });
  assert.equal(ui.calls[0][2], "event-1");
  assert.deepEqual(ui.calls[0][1].artists, [{ name: "Banda Sur", email: "" }]);
});

test("new event can add an artist row and cancel it back to no artists", async () => {
  const ui = harness();
  add(ui.render()).props.onClick();
  let tree = ui.render();
  const cancel = find(tree, (node) => node.type === "button" && node.props.children === "Cancelar esta fila");
  assert.equal(cancel.length, 1);
  cancel[0].props.onClick();
  tree = ui.render();
  assert.equal(inputs(tree).filter((input) => input.props.type === "email").length, 0);
  await form(tree).props.onSubmit({ preventDefault() {} });
  assert.deepEqual(ui.calls[0][1].artists, []);
});
