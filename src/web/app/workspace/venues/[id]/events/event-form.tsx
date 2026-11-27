"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { saveEvent, type EventInput } from "./actions";
import type { PublicationStatus } from "./publication-controls";

export type VenueEvent = EventInput & { id: string; status: string; publication_status: PublicationStatus };

const empty: EventInput = { title: "", description: "", fee_kind: "fixed", fee_value: 0, default_price_minor: null, max_tickets_per_order: 1, artists: [{ name: "", email: "" }], images: [] };

export function EventForm({ venueId, initial }: { venueId: string; initial?: VenueEvent }) {
  const router = useRouter();
  const [value, setValue] = useState<EventInput>(initial ?? empty);
  const [imageText, setImageText] = useState(initial?.images.map((item) => item.url).join("\n") ?? "");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setFields({});
    const images = imageText.split("\n").map((url) => url.trim()).filter(Boolean).map((url) => ({ url, alt: value.title }));
    const result = await saveEvent(venueId, { ...value, images }, initial?.id);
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
      <input required value={value.title} onChange={(e) => setValue({ ...value, title: e.target.value })} className="w-full rounded-md border border-border px-3 py-2" aria-invalid={Boolean(fields.title)} aria-describedby={fields.title ? "title-error" : undefined} />
      {fields.title && <span id="title-error" className="block text-sm text-destructive">{fields.title}</span>}
    </label>
    <label className="block space-y-1 font-medium">Descripción
      <textarea required rows={5} value={value.description} onChange={(e) => setValue({ ...value, description: e.target.value })} className="w-full rounded-md border border-border px-3 py-2" aria-invalid={Boolean(fields.description)} />
      {fields.description && <span className="block text-sm text-destructive">{fields.description}</span>}
    </label>
      </div>
    </section>
    <section className="workspace-editor-panel" aria-labelledby="editor-identity-title">
      <div className="workspace-editor-panel-heading"><span>02</span><div><p className="workspace-eyebrow">QUIÉNES PARTICIPAN</p><h2 id="editor-identity-title">Artistas e imágenes</h2><p>Presentá a quienes hacen posible el encuentro.</p></div></div>
      <div className="workspace-editor-fields">
    <fieldset className="space-y-3"><legend className="font-medium">Artistas asociados</legend>
      {value.artists.map((artist, index) => <div key={index} className="grid gap-2 rounded-md border p-3 sm:grid-cols-2">
        <label>Nombre<input value={artist.name} onChange={(e) => setValue({ ...value, artists: value.artists.map((item, i) => i === index ? { ...item, name: e.target.value } : item) })} className="mt-1 w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields[`artists.${index}.name`])} />{fields[`artists.${index}.name`] && <span className="block text-sm text-destructive">{fields[`artists.${index}.name`]}</span>}</label>
        <label>Correo para avisos, opcional<input type="email" value={artist.email} onChange={(e) => setValue({ ...value, artists: value.artists.map((item, i) => i === index ? { ...item, email: e.target.value } : item) })} className="mt-1 w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields[`artists.${index}.email`])} />{fields[`artists.${index}.email`] && <span className="block text-sm text-destructive">{fields[`artists.${index}.email`]}</span>}</label>
      </div>)}
      {fields.artists && <p className="text-sm text-destructive">{fields.artists}</p>}
      <Button type="button" variant="outline" onClick={() => setValue({ ...value, artists: [...value.artists, { name: "", email: "" }] })}>Agregar artista</Button>
    </fieldset>
    <label className="block space-y-1 font-medium">Imágenes, una URL por línea
      <textarea rows={3} value={imageText} onChange={(e) => setImageText(e.target.value)} className="w-full rounded-md border px-3 py-2" />
      {(fields.images || Object.keys(fields).some((key) => key.startsWith("images."))) && <span className="block text-sm text-destructive">{fields.images || "Revisá las URL de las imágenes y reintentá."}</span>}
    </label>
      </div>
    </section>
    <section className="workspace-editor-panel" aria-labelledby="editor-sales-title">
      <div className="workspace-editor-panel-heading"><span>03</span><div><p className="workspace-eyebrow">VENTA DE ENTRADAS</p><h2 id="editor-sales-title">Precios y límites</h2><p>Definí el cargo de servicio, el precio inicial y cuántas entradas se pueden comprar por pedido.</p></div></div>
      <div className="workspace-editor-fields">
    <fieldset className="space-y-3"><legend className="font-medium">Cargo de servicio por entrada</legend>
      <div className="flex flex-wrap gap-4"><label><input type="radio" checked={value.fee_kind === "fixed"} onChange={() => setValue({ ...value, fee_kind: "fixed", fee_value: 0 })} /> Importe fijo</label><label><input type="radio" checked={value.fee_kind === "percent"} onChange={() => setValue({ ...value, fee_kind: "percent", fee_value: 0 })} /> Porcentaje</label></div>
      <label className="block">{value.fee_kind === "fixed" ? "Centavos ARS" : "Puntos básicos (1000 = 10 %)"}<input type="number" min="0" step="1" required value={value.fee_value} onChange={(e) => setValue({ ...value, fee_value: Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" /></label>
      {fields.fee_value && <p className="text-sm text-destructive">{fields.fee_value}</p>}
    </fieldset>
    <fieldset className="grid gap-4 sm:grid-cols-2"><legend className="font-medium">Precio inicial y límite por compra</legend>
      <label className="block">Precio<input type="number" min="1" step="1" value={value.default_price_minor ?? ""} onChange={(e) => setValue({ ...value, default_price_minor: e.target.value ? Number(e.target.value) : null })} className="mt-1 block w-full rounded-md border px-3 py-2" /><span className="workspace-field-hint">Opcional, en centavos de ARS. Se propone al crear una función; después podés cambiarlo para esa función.</span>{fields.default_price_minor && <span className="block text-sm text-destructive">{fields.default_price_minor}</span>}</label>
      <label className="block">Máximo de entradas por pedido<input type="number" min="1" step="1" required value={value.max_tickets_per_order} onChange={(e) => setValue({ ...value, max_tickets_per_order: Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2" /><span className="workspace-field-hint">Cantidad que una persona puede comprar en un pedido.</span>{fields.max_tickets_per_order && <span className="block text-sm text-destructive">{fields.max_tickets_per_order}</span>}</label>
    </fieldset>
    <div className="workspace-presale-guidance"><p className="workspace-eyebrow">POR FUNCIÓN</p><h3>Preventas y precios por etapa</h3><p>La preventa se arma en cada función: definí cuándo abre, su precio y el cupo. Podés agregar otra etapa para la venta general.</p>{initial ? <a href={`/workspace/venues/${venueId}/events/${initial.id}/performances`}>Ir a las funciones para configurar preventas ↗</a> : <p>Primero guardá el evento y agregá una función.</p>}</div>
      </div>
    </section>
    {initial && <label className="workspace-editor-active"><input type="checkbox" checked={value.is_active ?? true} onChange={(e) => setValue({ ...value, is_active: e.target.checked })} /><span><strong>Evento activo</strong><small>Al desactivarlo, deja de mostrarse en la cartelera pública.</small></span></label>}
    <div className="workspace-editor-submit"><p>{initial ? "Guardá los cambios de la ficha. La publicación se gestiona por separado." : "Se guardará como borrador privado."}</p><Button type="submit" disabled={saving}>{saving ? "Guardando…" : initial ? "Guardar cambios" : "Crear evento"}</Button></div>
  </form>;
}
