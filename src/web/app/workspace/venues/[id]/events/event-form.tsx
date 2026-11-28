"use client";

import { moneyInput, parseMoneyInput } from "@/lib/money";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { saveEvent, type EventInput } from "./actions";
import { imageErrors } from "./event-payload";
import type { PublicationStatus } from "./publication-controls";

export type VenueEvent = EventInput & { id: string; status: string; publication_status: PublicationStatus };

const empty: EventInput = { title: "", description: "", fee_kind: "fixed", fee_value: "0", default_price: null, max_tickets_per_order: 1, artists: [{ name: "", email: "" }], images: [] };

export function EventForm({ venueId, initial }: { venueId: string; initial?: VenueEvent }) {
  const router = useRouter();
  const [value, setValue] = useState<EventInput>(initial ? {
    ...initial,
    fee_value: typeof initial.fee_value === "string" ? moneyInput(initial.fee_value) : initial.fee_value,
    default_price: initial.default_price === null ? null : moneyInput(initial.default_price),
  } : empty);
  const [imageText, setImageText] = useState(initial?.images.map((item) => item.url).join("\n") ?? "");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const errorOf = (key: string) => fields[key] ? { "aria-invalid": true, "aria-describedby": `${key.replaceAll(".", "-")}-error` } : { "aria-invalid": false };
  const errorText = (key: string) => fields[key] && <span id={`${key.replaceAll(".", "-")}-error`} className="block text-sm text-destructive">{fields[key]}</span>;
  const imageLines = imageErrors(fields);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setFields({});
    const images = imageText.split("\n").map((url) => url.trim()).filter(Boolean).map((url) => ({ url, alt: value.title }));
    const feeValue = value.fee_kind === "fixed" ? parseMoneyInput(String(value.fee_value)) ?? "" : value.fee_value;
    const defaultPrice = value.default_price === null ? null : parseMoneyInput(value.default_price) ?? "";
    const result = await saveEvent(venueId, { ...value, images, fee_value: feeValue, default_price: defaultPrice }, initial?.id);
    setSaving(false);
    if (!result.ok) { setMessage(result.message); setFields(result.fields ?? {}); return; }
    router.push(`/workspace/venues/${venueId}/events/${result.id}`);
    router.refresh();
  }

  return <form onSubmit={submit} className="workspace-event-form">
    {message && <Alert>{message}</Alert>}
    <section className="workspace-editor-panel" aria-labelledby="editor-basics-title">
      <div className="workspace-editor-panel-heading"><span>01</span><div><p className="workspace-eyebrow">LA PROPUESTA</p><h2 id="editor-basics-title">Información principal</h2><p>Lo primero que verá el público al encontrar tu evento.</p></div></div>
      <div className="workspace-editor-fields">
    <label className="block space-y-1 font-medium">Título
      <input required value={value.title} onChange={(e) => setValue({ ...value, title: e.target.value })} className="w-full rounded-md border border-border px-3 py-2" {...errorOf("title")} />
      {errorText("title")}
    </label>
    <label className="block space-y-1 font-medium">Descripción
      <textarea required rows={5} value={value.description} onChange={(e) => setValue({ ...value, description: e.target.value })} className="w-full rounded-md border border-border px-3 py-2" {...errorOf("description")} />
      {errorText("description")}
    </label>
      </div>
    </section>
    <section className="workspace-editor-panel" aria-labelledby="editor-identity-title">
      <div className="workspace-editor-panel-heading"><span>02</span><div><p className="workspace-eyebrow">QUIÉNES PARTICIPAN</p><h2 id="editor-identity-title">Artistas e imágenes</h2><p>Presentá a quienes hacen posible el encuentro.</p></div></div>
      <div className="workspace-editor-fields">
    <fieldset className="space-y-3"><legend className="font-medium">Artistas asociados</legend>
      {value.artists.map((artist, index) => <div key={index} className="grid gap-2 rounded-md border p-3 sm:grid-cols-2">
        <label>Nombre<input value={artist.name} onChange={(e) => setValue({ ...value, artists: value.artists.map((item, i) => i === index ? { ...item, name: e.target.value } : item) })} className="mt-1 w-full rounded-md border px-3 py-2" {...errorOf(`artists.${index}.name`)} />{errorText(`artists.${index}.name`)}</label>
        <label>Correo para avisos, opcional<input type="email" value={artist.email} onChange={(e) => setValue({ ...value, artists: value.artists.map((item, i) => i === index ? { ...item, email: e.target.value } : item) })} className="mt-1 w-full rounded-md border px-3 py-2" {...errorOf(`artists.${index}.email`)} />{errorText(`artists.${index}.email`)}</label>
        {errorText(`artists.${index}`)}
      </div>)}
      {errorText("artists")}
      <Button type="button" variant="outline" onClick={() => setValue({ ...value, artists: [...value.artists, { name: "", email: "" }] })}>Agregar artista</Button>
    </fieldset>
    <label className="block space-y-1 font-medium">Imágenes, una URL por línea
      <textarea rows={3} value={imageText} onChange={(e) => setImageText(e.target.value)} className="w-full rounded-md border px-3 py-2" aria-invalid={imageLines.length > 0} aria-describedby={imageLines.length > 0 ? "images-error" : undefined} />
      {imageLines.length > 0 && <span id="images-error" className="block text-sm text-destructive">{imageLines.map((line) => <span key={line} className="block">{line}</span>)}</span>}
    </label>
      </div>
    </section>
    <section className="workspace-editor-panel" aria-labelledby="editor-sales-title">
      <div className="workspace-editor-panel-heading"><span>03</span><div><p className="workspace-eyebrow">VENTA DE ENTRADAS</p><h2 id="editor-sales-title">Precios y límites</h2><p>Definí el cargo de servicio, el precio inicial y cuántas entradas se pueden comprar por pedido.</p></div></div>
      <div className="workspace-editor-fields">
    <fieldset className="space-y-3"><legend className="font-medium">Cargo de servicio por entrada</legend>
      <div className="flex flex-wrap gap-4"><label><input type="radio" checked={value.fee_kind === "fixed"} onChange={() => setValue({ ...value, fee_kind: "fixed", fee_value: "0" })} /> Importe fijo</label><label><input type="radio" checked={value.fee_kind === "percent"} onChange={() => setValue({ ...value, fee_kind: "percent", fee_value: 0 })} /> Porcentaje</label></div>
      {errorText("fee_kind")}
      <label className="block">{value.fee_kind === "fixed" ? "Importe en ARS" : "Puntos básicos (1000 = 10 %)"}<input type={value.fee_kind === "percent" ? "number" : "text"} inputMode={value.fee_kind === "fixed" ? "decimal" : undefined} min="0" step="1" required value={value.fee_value} onChange={(e) => setValue({ ...value, fee_value: value.fee_kind === "fixed" ? e.target.value : Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" {...errorOf("fee_value")} /></label>
      {errorText("fee_value")}
    </fieldset>
    <fieldset className="grid gap-4 sm:grid-cols-2"><legend className="font-medium">Precio inicial y límite por compra</legend>
      <label className="block">Precio<input inputMode="decimal" value={value.default_price ?? ""} onChange={(e) => setValue({ ...value, default_price: e.target.value || null })} className="mt-1 block w-full rounded-md border px-3 py-2" {...errorOf("default_price")} /><span className="workspace-field-hint">Opcional, en ARS. Se propone al crear una función; después podés cambiarlo para esa función.</span>{errorText("default_price")}</label>
      <label className="block">Máximo de entradas por pedido<input type="number" min="1" step="1" required value={value.max_tickets_per_order} onChange={(e) => setValue({ ...value, max_tickets_per_order: Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2" {...errorOf("max_tickets_per_order")} /><span className="workspace-field-hint">Cantidad que una persona puede comprar en un pedido.</span>{errorText("max_tickets_per_order")}</label>
    </fieldset>
    <div className="workspace-presale-guidance"><p className="workspace-eyebrow">POR FUNCIÓN</p><h3>Preventas y precios por etapa</h3><p>La preventa se arma en cada función: definí cuándo abre, su precio y el cupo. Podés agregar otra etapa para la venta general.</p>{initial ? <a href={`/workspace/venues/${venueId}/events/${initial.id}/performances`}>Ir a las funciones para configurar preventas ↗</a> : <p>Primero guardá el evento y agregá una función.</p>}</div>
      </div>
    </section>
    {initial && <label className="workspace-editor-active"><input type="checkbox" checked={value.is_active ?? true} onChange={(e) => setValue({ ...value, is_active: e.target.checked })} {...errorOf("is_active")} /><span><strong>Evento activo</strong><small>Al desactivarlo, deja de mostrarse en la cartelera pública.</small>{errorText("is_active")}</span></label>}
    <div className="workspace-editor-submit"><p>{initial ? "Guardá los cambios de la ficha. La publicación se gestiona por separado." : "Se guardará como borrador privado."}</p><Button type="submit" disabled={saving}>{saving ? "Guardando…" : initial ? "Guardar cambios" : "Crear evento"}</Button></div>
  </form>;
}
