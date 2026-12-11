import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";

const require = createRequire(import.meta.url);
const file = path.resolve("app/venues/[id]/events/[eventId]/performances/[performanceId]/quote/quote-form.tsx");
const javascript = ts.transpileModule(readFileSync(file, "utf8"), {
  compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText;
const exports = {};
const component = (tag) => ({ children, ...props }) => React.createElement(tag, props, children);
const moduleRequire = (name) => {
  if (name === "react" || name === "react/jsx-runtime") return require(name);
  if (name === "@/components/ui/alert") return { Alert: component("aside") };
  if (name === "@/components/ui/button") return { Button: component("button") };
  if (name === "@/lib/money") return { money: (value) => `$ ${value}` };
  return {};
};
new Function("require", "exports", javascript)(moduleRequire, exports);

test("checkout shows the current platform limit beside the quantity input", () => {
  const html = renderToStaticMarkup(React.createElement(exports.QuoteForm, { performanceId: "demo", maxQuantity: 6 }));
  assert.match(html, /Cantidad de entradas \(máximo 6 entradas por pedido\)/);
  assert.match(html, /type="number" min="1" max="6"/);
});
