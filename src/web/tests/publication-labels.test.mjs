import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import test from "node:test";
import ts from "typescript";

const require = createRequire(import.meta.url);
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const source = readFileSync("app/workspace/venues/[id]/events/publication-controls.tsx", "utf8");
const javascript = ts.transpileModule(source, { compilerOptions: {
  jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
} }).outputText;
const exports = {};
new Function("require", "exports", javascript)((name) => ({
  react: React,
  "react/jsx-runtime": require("react/jsx-runtime"),
  "next/navigation": { useRouter: () => ({ refresh() {} }) },
  "@/components/ui/alert": { Alert: "aside" },
  "@/components/ui/button": { Button: "button" },
  "./publication-actions": { changePublication: async () => ({ ok: true }) },
  "./publication-controls.css": {},
})[name], exports);
const { PublicationControls } = exports;

function render(props) {
  return renderToStaticMarkup(React.createElement(PublicationControls, {
    venueId: "v1", eventId: "e1", timezone: "America/Argentina/Buenos_Aires", ...props,
  }));
}

for (const [name, performanceId] of [["evento", undefined], ["función", "p1"]]) {
  test(`la acción para dejar de publicar ${name === "evento" ? "el evento" : "la función"} dice «Despublicar»`, () => {
    const published = render({ performanceId, status: { state: "public", effective_at: null, blocked_by: null } });
    assert.match(published, /<summary>Despublicar<\/summary>/);
    const subject = name === "evento" ? "este evento" : "esta función";
    assert.ok(published.includes(`Confirmo que quiero despublicar ${subject}.`));
    assert.match(published, />Despublicar<\/button>/);
    const scheduled = render({ performanceId, status: { state: "scheduled", effective_at: null, blocked_by: null } });
    assert.ok(scheduled.includes(`Confirmo que quiero cancelar la programación y despublicar ${subject}.`));
    assert.match(scheduled, />Cancelar y despublicar<\/button>/);
    for (const html of [published, scheduled]) assert.doesNotMatch(html, /ocultar/i);
  });
}

for (const [performanceId, label, adjective] of [[undefined, "Despublicado", "despublicado"], ["p1", "Despublicada", "despublicada"]]) {
  test(`el estado resultante se llama «${label}»`, () => {
    const hidden = render({ performanceId, status: { state: "hidden", effective_at: "2026-12-01T13:00:00Z", blocked_by: null } });
    assert.match(hidden, new RegExp(`data-state="hidden">${label}</strong>`));
    assert.match(hidden, new RegExp(`${label} desde`));
    const scheduled = render({ performanceId, status: { state: "scheduled", effective_at: null, blocked_by: null } });
    assert.match(scheduled, new RegExp(`quedará ${adjective} y no se publicará`));
    const blocked = render({ performanceId, status: { state: "hidden", effective_at: null, blocked_by: "event" } });
    for (const html of [hidden, scheduled, blocked]) assert.doesNotMatch(html, /ocult/i);
  });
}
