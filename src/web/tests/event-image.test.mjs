import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import test from "node:test";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import * as artistRows from "../app/workspace/venues/[id]/events/artist-rows.ts";

const require = createRequire(import.meta.url);
const base = "app/workspace/venues/[id]/events/";
function load(file, imports) {
  const source = readFileSync(path.resolve(file), "utf8");
  const javascript = ts.transpileModule(source, { compilerOptions: {
    jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
  } }).outputText;
  const exports = {};
  new Function("require", "exports", javascript)((name) => imports[name] ?? require(name), exports);
  return exports;
}

test("uploadEventImage sends multipart image and alt to the scoped endpoint and maps failures", async () => {
  const calls = [];
  const actions = load(`${base}event-image-actions.ts`, {
    "next/headers": { cookies: async () => ({ get: (key) => ({ value: key === "sessionid" ? "session" : "csrf" }) }) },
    "@/lib/api": { apiBase: "https://api.example.test" },
  });
  const originalFetch = globalThis.fetch;
  try {
    globalThis.fetch = async (url, options) => {
      calls.push({ url, options });
      return { ok: true, json: async () => ({ image: { url: "https://api.example.test/media/cartel.png", alt: "Cartel" } }) };
    };
    const file = new File(["png bytes"], "cartel.png", { type: "image/png" });
    assert.deepEqual(await actions.uploadEventImage("venue 1", "event 2", file, "Cartel"), {
      ok: true, image: { url: "https://api.example.test/media/cartel.png", alt: "Cartel" },
    });
    assert.equal(calls[0].url, "https://api.example.test/api/v1/venues/venue%201/events/event%202/image/");
    assert.equal(calls[0].options.method, "POST");
    assert.equal(calls[0].options.body.get("image"), file);
    assert.equal(calls[0].options.body.get("image_alt"), "Cartel");
    assert.equal(calls[0].options.headers["Content-Type"], undefined);
    assert.deepEqual(await actions.updateEventImageAlt("venue 1", "event 2", "Nuevo alt", "events/old.png"), {
      ok: true, image: { url: "https://api.example.test/media/cartel.png", alt: "Cartel" },
    });
    assert.equal(calls[1].options.method, "PATCH");
    assert.equal(calls[1].options.body.get("image_alt"), "Nuevo alt");
    assert.equal(calls[1].options.body.get("image_version"), "events/old.png");
    assert.equal(calls[1].options.body.get("image"), null);
    globalThis.fetch = async () => ({ ok: false, json: async () => ({ message: "Revisá", fields: { image_alt: "Falta alt" } }) });
    assert.deepEqual(await actions.uploadEventImage("v", "e", file, ""), {
      ok: false, message: "Revisá", fields: { image_alt: "Falta alt" },
    });
  } finally { globalThis.fetch = originalFetch; }
});

test("FilePond selection previews the image, releases temporary URLs, and handles errors and success", async (t) => {
  const values = [];
  let cursor = 0;
  let refreshes = 0;
  let cropConfirmed = 0;
  let cropCancelled = 0;
  let registeredPlugins = [];
  let submittedFile;
  let submittedAlt;
  let deletes = 0;
  let nextPreview = 0;
  const revoked = [];
  t.mock.method(URL, "createObjectURL", () => `blob:preview-${++nextPreview}`);
  t.mock.method(URL, "revokeObjectURL", (url) => revoked.push(url));
  const sourceRef = { current: null };
  let unmount;
  let refCursor = 0;
  let memo;
  let effectCursor = 0;
  const effects = [];
  let result = { ok: false, message: "Revisá", fields: { image_alt: "Describí la imagen" } };
  const hooks = {
    useState(initial) {
      const index = cursor++;
      if (!(index in values)) values[index] = initial;
      return [values[index], (value) => { values[index] = value; }];
    },
    useRef: () => [sourceRef][refCursor++],
    useMemo: (factory) => memo ??= factory(),
    useEffect(effect, deps) {
      const index = effectCursor++;
      if (!effects[index] || deps.some((value, i) => value !== effects[index].deps[i])) {
        effects[index]?.cleanup?.();
        const cleanup = effect();
        effects[index] = { deps, cleanup };
        if (index === 0) unmount = cleanup;
      }
    },
  };
  const form = load(`${base}event-image-form.tsx`, {
    react: hooks,
    "react/jsx-runtime": require("react/jsx-runtime"),
    "next/navigation": { useRouter: () => ({ refresh: () => refreshes++ }) },
    "@/components/ui/alert": { Alert: "aside" },
    "@/components/ui/button": { Button: "button" },
    "react-filepond": { FilePond: "file-pond", registerPlugin(...plugins) { registeredPlugins = plugins; } },
    "filepond-plugin-file-validate-type": { __esModule: true, default() {} },
    "filepond-plugin-file-validate-size": { __esModule: true, default() {} },
    "filepond-plugin-image-preview": { __esModule: true, default() {} },
    "filepond-plugin-image-edit": { __esModule: true, default() {} },
    "./event-image": { EventImage: "img" },
    "./event-image-cropper": { EventImageCropDialog: "crop-dialog" },
    "./event-image-actions": { uploadEventImage: async (_venue, _event, selected, selectedAlt) => { submittedFile = selected; submittedAlt = selectedAlt; return result; }, deleteEventImage: async () => { deletes++; return { ok: true, image: null }; } },
  });
  const render = () => { cursor = 0; refCursor = 0; effectCursor = 0; return form.EventImageForm({ venueId: "v", eventId: "e", image: null }); };
  const nodes = (node) => node == null || typeof node !== "object" ? [] : [node, ...React.Children.toArray(node.props?.children).flatMap(nodes)];
  let tree = render();
  const pond = () => nodes(tree).find((node) => node.type === "file-pond");
  const saveButton = () => nodes(tree).find((node) => node.type === "button" && node.props.type === "submit");
  assert.equal(saveButton().props.disabled, true);
  assert.deepEqual(pond().props.acceptedFileTypes, ["image/jpeg", "image/png", "image/webp"]);
  assert.equal(pond().props.maxFiles, 1);
  assert.equal(pond().props.credits, false);
  assert.equal(pond().props.maxFileSize, String(1024 * 1024));
  assert.equal(pond().props.instantUpload, false);
  assert.equal(pond().props.allowProcess, false);
  assert.equal(registeredPlugins.length, 4);
  assert.equal(pond().props.imagePreviewMaxHeight, 160);
  assert.equal(typeof pond().props.imageEditEditor.open, "function");
  assert.match(pond().props.labelIdle, /Elegir archivo/);
  assert.match(pond().props.labelIdle, /workspace-image-drop-copy">Arrastrá una imagen acá<\/span><span class="filepond--label-action">Elegir archivo/);
  assert.doesNotMatch(JSON.stringify(tree), /Nombre de la imagen/);
  assert.doesNotMatch(JSON.stringify(tree), /Archivo seleccionado|Ningún archivo seleccionado/);
  const droppedFile = new File(["x"], "a.png", { type: "image/png" });
  pond().props.onupdatefiles([{ file: droppedFile }]);
  tree = render();
  assert.equal(saveButton().props.disabled, false);
  assert.match(JSON.stringify(tree), /Texto alternativo/);
  assert.doesNotMatch(JSON.stringify(tree), /Archivo seleccionado/);
  assert.deepEqual(pond().props.files, [droppedFile]);
  assert.equal(nodes(tree).some((node) => node.type === "img"), false);
  assert.doesNotMatch(JSON.stringify(tree), /Vista previa/);
  const altInput = nodes(tree).find((node) => node.type === "input" && node.props.maxLength === 250);
  assert.equal(altInput.props.value, "");
  altInput.props.onChange({ target: { value: "Cartel del evento" } });
  tree = render();
  assert.equal(nodes(tree).find((node) => node.type === "input" && node.props.maxLength === 250).props.value, "Cartel del evento");
  assert.equal(nodes(tree).some((node) => node.type === "button" && node.props.children === "Recortar imagen"), false);
  pond().props.imageEditEditor.onconfirm = () => cropConfirmed++;
  pond().props.imageEditEditor.oncancel = () => cropCancelled++;
  pond().props.imageEditEditor.open(droppedFile, {});
  tree = render();
  const cropEditor = nodes(tree).find((node) => node.type === "crop-dialog");
  assert.equal(cropEditor.props.file, droppedFile);
  const croppedFile = new File(["crop"], "a-recortada.png", { type: "image/png" });
  cropEditor.props.onCropped(croppedFile);
  tree = render();
  assert.deepEqual(pond().props.files, [croppedFile]);
  assert.equal(cropConfirmed, 1);
  assert.deepEqual(revoked, ["blob:preview-1"]);
  pond().props.imageEditEditor.open(croppedFile, {});
  tree = render();
  nodes(tree).find((node) => node.type === "crop-dialog").props.onCancel();
  tree = render();
  assert.equal(cropCancelled, 1);
  assert.equal(nodes(tree).some((node) => node.type === "crop-dialog"), false);
  const submit = () => nodes(tree).find((node) => node.type === "form").props.onSubmit({ preventDefault() {} });
  await submit();
  tree = render();
  assert.equal(submittedFile, croppedFile);
  assert.equal(submittedAlt, "Cartel del evento");
  assert.equal(refreshes, 0);
  assert.match(JSON.stringify(tree), /Describí la imagen/);
  pond().props.onwarning({ main: "Formato no admitido" }, { file: new File(["x"], "bad.pdf", { type: "application/pdf" }) });
  tree = render();
  assert.match(JSON.stringify(tree), /Subí un JPEG, PNG o WebP válido/);
  assert.equal(nodes(tree).some((node) => node.type === "input" && node.props.maxLength === 250), false);
  assert.equal(nodes(tree).some((node) => node.type === "img"), false);
  assert.deepEqual(revoked, ["blob:preview-1", "blob:preview-2"]);
  pond().props.onerror({ main: "Archivo grande" }, { file: new File([new Uint8Array(1024 * 1024 + 1)], "big.png", { type: "image/png" }) });
  tree = render();
  assert.match(JSON.stringify(tree), /Subí una imagen de hasta 1 MB/);
  pond().props.onupdatefiles([{ file: droppedFile }]);
  tree = render();
  assert.doesNotMatch(JSON.stringify(tree), /Archivo seleccionado/);
  assert.equal(nodes(tree).find((node) => node.type === "input" && node.props.maxLength === 250).props.value, "");
  nodes(tree).find((node) => node.type === "input" && node.props.maxLength === 250).props.onChange({ target: { value: "Cartel final" } });
  tree = render();
  assert.deepEqual(pond().props.files, [droppedFile]);
  assert.deepEqual(revoked, ["blob:preview-1", "blob:preview-2"]);
  result = { ok: true, image: { url: "/media/events/a.png", alt: "Cartel final" } };
  await submit();
  tree = render();
  assert.equal(refreshes, 1);
  assert.equal(saveButton().props.disabled, true);
  assert.equal(submittedAlt, "Cartel final");
  assert.match(JSON.stringify(tree), /Reemplazar imagen|Arrastrá una imagen acá/);
  assert.doesNotMatch(JSON.stringify(tree), /Nombre de la imagen/);
  assert.equal(pond().props.files.length, 0);
  assert.equal(nodes(tree).find((node) => node.type === "img").props.alt, "Cartel final");
  assert.match(JSON.stringify(tree), /figcaption/);
  const removeButton = nodes(tree).find((node) => node.type === "button" && node.props["aria-label"] === "Quitar imagen");
  assert.match(removeButton.props.className, /filepond--file-action-button/);
  assert.equal(nodes(removeButton).some((node) => node.type === "svg"), true);
  assert.deepEqual(revoked, ["blob:preview-1", "blob:preview-2", "blob:preview-3"]);
  await removeButton.props.onClick();
  tree = render();
  assert.equal(deletes, 1);
  assert.equal(refreshes, 2);
  assert.equal(nodes(tree).some((node) => node.type === "img"), false);
  assert.equal(saveButton().props.disabled, true);
  assert.match(pond().props.labelIdle, /Arrastrá una imagen acá/);
  assert.doesNotMatch(JSON.stringify(tree), /Imagen eliminada/);
  pond().props.onupdatefiles([{ file: droppedFile }]);
  tree = render();
  pond().props.onremovefile(null, { file: droppedFile });
  tree = render();
  assert.equal(nodes(tree).some((node) => node.type === "input" && node.props.maxLength === 250), false);
  assert.equal(saveButton().props.disabled, true);
  assert.deepEqual(pond().props.files, []);
  pond().props.onupdatefiles([{ file: droppedFile }]);
  tree = render();
  pond().props.onupdatefiles([]);
  tree = render();
  assert.equal(nodes(tree).some((node) => node.type === "input" && node.props.maxLength === 250), false);
  assert.deepEqual(pond().props.files, []);
  pond().props.onupdatefiles([{ file: droppedFile }]);
  unmount();
  assert.deepEqual(revoked, ["blob:preview-1", "blob:preview-2", "blob:preview-3", "blob:preview-4", "blob:preview-5", "blob:preview-6"]);
});

test("an image already saved loads as a named preview and its X restores the initial selector", async () => {
  const values = [];
  let cursor = 0;
  let deletes = 0;
  let refreshes = 0;
  let replacement = { ok: false, message: "Falló la carga" };
  let altUpdates = 0;
  let submittedVersion;
  const saved = { url: "/media/events/saved.png", alt: "Afiche editado", version: "events/saved.png" };
  const form = load(`${base}event-image-form.tsx`, {
    react: {
      useState(initial) { const index = cursor++; if (!(index in values)) values[index] = initial; return [values[index], (value) => { values[index] = value; }]; },
      useRef: () => ({ current: null }), useMemo: (factory) => factory(), useEffect: () => {},
    },
    "react/jsx-runtime": require("react/jsx-runtime"),
    "next/navigation": { useRouter: () => ({ refresh: () => refreshes++ }) },
    "@/components/ui/alert": { Alert: "aside" },
    "@/components/ui/button": { Button: "button" },
    "react-filepond": { FilePond: "file-pond", registerPlugin() {} },
    "filepond-plugin-file-validate-type": { __esModule: true, default() {} },
    "filepond-plugin-file-validate-size": { __esModule: true, default() {} },
    "filepond-plugin-image-preview": { __esModule: true, default() {} },
    "filepond-plugin-image-edit": { __esModule: true, default() {} },
    "./event-image": { EventImage: "img" },
    "./event-image-cropper": { EventImageCropDialog: "crop-dialog" },
    "./event-image-actions": { uploadEventImage: async () => replacement, updateEventImageAlt: async (_venue, _event, _alt, version) => { altUpdates++; submittedVersion = version; return { ok: true, image: { ...saved, alt: "Alt corregido" } }; }, deleteEventImage: async () => { deletes++; return { ok: true, image: null }; } },
  });
  const render = () => { cursor = 0; return form.EventImageForm({ venueId: "v", eventId: "e", image: saved }); };
  const nodes = (node) => node == null || typeof node !== "object" ? [] : [node, ...React.Children.toArray(node.props?.children).flatMap(nodes)];
  let tree = render();
  assert.equal(nodes(tree).find((node) => node.type === "img").props.alt, "Afiche editado");
  assert.equal(nodes(tree).find((node) => node.type === "figcaption").props.children, "Afiche editado");
  assert.equal(nodes(tree).some((node) => node.type === "file-pond"), true);
  const forms = () => nodes(tree).filter((node) => node.type === "form");
  const pond = () => nodes(tree).find((node) => node.type === "file-pond");
  pond().props.onupdatefiles([{ file: new File(["x"], "new.png", { type: "image/png" }) }]);
  tree = render();
  await forms()[1].props.onSubmit({ preventDefault() {} });
  tree = render();
  assert.equal(nodes(tree).find((node) => node.type === "img").props.alt, "Afiche editado");
  assert.match(JSON.stringify(tree), /Falló la carga/);
  assert.equal(deletes, 0);
  replacement = { ok: true, image: { url: "/media/events/new.png", alt: "Nuevo cartel", version: "events/new.png" } };
  await forms()[1].props.onSubmit({ preventDefault() {} });
  tree = render();
  assert.equal(nodes(tree).find((node) => node.type === "img").props.alt, "Nuevo cartel");
  const altField = nodes(tree).find((node) => node.type === "input" && node.props.value === "Nuevo cartel");
  altField.props.onChange({ target: { value: "Alt corregido" } });
  tree = render();
  await forms()[0].props.onSubmit({ preventDefault() {} });
  tree = render();
  assert.equal(altUpdates, 1);
  assert.equal(submittedVersion, "events/new.png");
  assert.equal(nodes(tree).find((node) => node.type === "img").props.alt, "Alt corregido");
  await nodes(tree).find((node) => node.type === "button" && node.props["aria-label"] === "Quitar imagen").props.onClick();
  tree = render();
  assert.equal(deletes, 1);
  assert.equal(refreshes, 3);
  assert.equal(nodes(tree).some((node) => node.type === "img"), false);
  assert.equal(nodes(tree).some((node) => node.type === "file-pond"), true);
});

test("crop uses the selected image rectangle and offers named keyboard handles without dimension fields", async (t) => {
  const oldBitmap = globalThis.createImageBitmap;
  const oldDocument = globalThis.document;
  const drawing = [];
  const transforms = [];
  let closed = false;
  globalThis.createImageBitmap = async () => ({ width: 1000, height: 500, close: () => { closed = true; } });
  globalThis.document = { createElement: () => ({
    width: 0, height: 0,
    getContext: () => ({
      scale: (...args) => transforms.push(["scale", ...args]),
      translate: (...args) => transforms.push(["translate", ...args]),
      rotate: (...args) => transforms.push(["rotate", ...args]),
      drawImage: (...args) => drawing.push(args),
    }),
    toBlob: (callback, type) => callback(new Blob(["cropped pixels"], { type })),
  }) };
  t.after(() => { globalThis.createImageBitmap = oldBitmap; globalThis.document = oldDocument; });
  const { cropEventImage, EventImageCropper } = load(`${base}event-image-cropper.tsx`, {
    react: { useState: (initial) => [initial, () => {}] },
    "react/jsx-runtime": require("react/jsx-runtime"),
    "@/components/ui/button": { Button: "button" },
    "@ui-sdk/react/image-cropper": {
      ImageCropper: "image-cropper", ImageCropperViewport: "crop-viewport", ImageCropperImage: "crop-image",
      ImageCropperSelection: "crop-selection", ImageCropperHandle: "crop-handle",
    },
  });
  const result = await cropEventImage(new File(["original"], "cartel.png", { type: "image/png" }),
    { x: 100, y: 100, width: 500, height: 200 });
  assert.equal(result.name, "cartel.png");
  assert.equal(result.type, "image/png");
  assert.deepEqual(transforms.slice(0, 2), [["scale", 1, 1], ["translate", 400, 150]]);
  assert.equal(drawing[0][0].width, 1000);
  assert.equal(closed, true);
  const tree = EventImageCropper({ file: new File(["x"], "x.png"), url: "blob:original", onCropped() {}, onCancel() {} });
  const nodes = (node) => node == null || typeof node !== "object" ? [] : [node, ...React.Children.toArray(node.props?.children).flatMap(nodes)];
  assert.equal(nodes(tree).filter((node) => node.type === "crop-handle").length, 4);
  assert.equal(nodes(tree).find((node) => node.type === "crop-selection").props["aria-label"], "Mover el marco de recorte");
  assert.equal(nodes(tree).filter((node) => node.type === "input" && node.props.type === "range").length, 0);
});

test("FilePond editor opens a modal cropper and Escape cancels it", () => {
  let opened = 0;
  let closed = 0;
  let cancelled = 0;
  let cleanup;
  const dialog = { current: { open: true, showModal: () => opened++, close: () => closed++ } };
  const { EventImageCropDialog } = load(`${base}event-image-cropper.tsx`, {
    react: { useRef: () => dialog, useEffect: (effect) => { cleanup = effect(); }, useState: () => [undefined, () => {}] },
    "react/jsx-runtime": require("react/jsx-runtime"),
    "@/components/ui/button": { Button: "button" },
    "@ui-sdk/react/image-cropper": {},
  });
  const tree = EventImageCropDialog({ file: new File(["x"], "x.png"), url: "blob:x", onCropped() {}, onCancel: () => cancelled++ });
  assert.equal(tree.type, "dialog");
  assert.equal(tree.props["aria-labelledby"], "event-crop-dialog-title");
  assert.equal(opened, 1);
  let prevented = false;
  tree.props.onCancel({ preventDefault: () => { prevented = true; } });
  assert.equal(prevented, true);
  assert.equal(cancelled, 1);
  cleanup();
  assert.equal(closed, 1);
});

test("public image falls back when the browser reports a load error", () => {
  let failed = false;
  const { PublicEventImage } = load("components/public-event-image.tsx", {
    react: { useState: () => [failed, (value) => { failed = value; }] },
    "react/jsx-runtime": require("react/jsx-runtime"),
  });
  const image = PublicEventImage({ url: "/broken.png", alt: "Cartel del concierto" });
  assert.equal(image.type, "img");
  assert.equal(image.props.alt, "Cartel del concierto");
  image.props.onError();
  const fallback = PublicEventImage({ url: "/broken.png", alt: "Cartel del concierto" });
  assert.equal(fallback.type, "div");
  assert.match(fallback.props.children, /Imagen no disponible/);
});

test("mocked editor response passes image data to public artwork; fallback handles load failure", async () => {
  const actions = load(`${base}event-image-actions.ts`, {
    "next/headers": { cookies: async () => ({ get: (key) => ({ value: key === "sessionid" ? "session" : "csrf" }) }) },
    "@/lib/api": { apiBase: "https://api.example.test" },
  });
  const originalFetch = globalThis.fetch;
  let result;
  try {
    globalThis.fetch = async () => ({ ok: true, json: async () => ({ image: { url: "/media/events/cartel.png", alt: "Cartel del concierto" } }) });
    result = await actions.uploadEventImage("venue", "event", new File(["image"], "cartel.png", { type: "image/png" }), "Cartel del concierto");
  } finally { globalThis.fetch = originalFetch; }
  assert.equal(result.ok, true);
  const event = { title: "Concierto", image: result.image };
  let failed = false;
  const { PublicEventImage } = load("components/public-event-image.tsx", {
    react: { useState: () => [failed, (value) => { failed = value; }] },
    "react/jsx-runtime": require("react/jsx-runtime"),
  });
  const { PublicArtwork } = load("components/public-artwork.tsx", {
    "react/jsx-runtime": require("react/jsx-runtime"),
    "@/components/public-event-image": { PublicEventImage },
  });
  const artwork = PublicArtwork({ title: event.title, image: event.image });
  const image = PublicEventImage(artwork.props.children.props);
  assert.equal(image.props.src, event.image.url);
  assert.equal(image.props.alt, event.image.alt);
  image.props.onError();
  assert.match(JSON.stringify(PublicEventImage(artwork.props.children.props)), /Imagen no disponible/);
});

test("edit form places image between principal information and artists with working form ownership", () => {
  const { EventForm } = load(`${base}event-form.tsx`, {
    "next/navigation": { useRouter: () => ({ push() {}, refresh() {} }) },
    "@/lib/money": { moneyInput: (value) => value, parseMoneyInput: (value) => value },
    "@/components/ui/alert": { Alert: "aside" },
    "@/components/ui/button": { Button: "button" },
    "./actions": { saveEvent: async () => ({ ok: true, id: "e" }) },
    "./event-payload": { eventInput: (value) => value },
    "./event-image-form": { EventImageForm: () => React.createElement("section", { id: "image-block" }, "02 Imagen") },
    "./artist-rows": artistRows,
  });
  const html = renderToStaticMarkup(React.createElement(EventForm, {
    venueId: "v", initial: {
      id: "e", title: "Prueba", description: "Evento", service_charge: "0.00",
      default_price: null, artists: [], image: null,
    },
  }));
  assert.ok(html.indexOf("Información principal") < html.indexOf("02 Imagen"));
  assert.ok(html.indexOf("02 Imagen") < html.indexOf("03</span>"));
  assert.ok(html.indexOf("03</span>") < html.indexOf("04</span>"));
  assert.match(html, /form="event-details-form"/);
  assert.match(html, /<form id="event-details-form"><\/form>/);
});
