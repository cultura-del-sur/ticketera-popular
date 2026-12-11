"use client";

import { moneyInput, parseMoneyInput } from "@/lib/money";
import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { saveEvent, type EventInput } from "./actions";
import { imageErrors } from "./event-payload";
import { addArtistRow, artistRows, removeNewArtistRow, updateArtistRow } from "./artist-rows";
import type { PublicationStatus } from "./publication-controls";

export type VenueEvent = EventInput & { id: string; status: string; publication_status: PublicationStatus };

const empty = (serviceCharge: string): EventInput => ({ title: "", description: "", service_charge: serviceCharge, default_price: null, artists: [{ name: "", email: "" }], images: [] });

export function EventForm({ venueId, initial, defaultServiceCharge = "0.00" }: { venueId: string; initial?: VenueEvent; defaultServiceCharge?: string }) {
  const router = useRouter();
  const [value, setValue] = useState<EventInput>(initial ? {
    ...initial,
    service_charge: moneyInput(initial.service_charge),
    default_price: initial.default_price === null ? null : moneyInput(initial.default_price),
  } : empty(moneyInput(defaultServiceCharge)));
  const [imageText, setImageText] = useState(initial?.images.map((item) => item.url).join("\n") ?? "");
  const [artists, setArtists] = useState(() => artistRows(initial?.artists ?? [{ name: "", email: "" }], !initial));
  const nextArtistId = useRef(initial ? 0 : 1);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const errorOf = (key: string) => fields[key] ? { "aria-invalid": true, "aria-describedby": `${key.replaceAll(".", "-")}-error` } : { "aria-invalid": false };
  const errorText = (key: string) => fields[key] && <span id={`${key.replaceAll(".", "-")}-error`} className="block text-sm text-destructive">{fields[key]}</span>;
  const imageLines = imageErrors(fields);

  function cancelArtist(key: string) {
    setArtists((current) => removeNewArtistRow(current, key));
    setFields((current) => Object.fromEntries(Object.entries(current).filter(([field]) => field !== "artists" && !field.startsWith("artists."))));
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setFields({});
    const images = imageText.split("\n").map((url) => url.trim()).filter(Boolean).map((url) => ({ url, alt: value.title }));
    const serviceCharge = parseMoneyInput(value.service_charge) ?? "";
    const defaultPrice = value.default_price === null ? null : parseMoneyInput(value.default_price) ?? "";
    const result = await saveEvent(venueId, { ...value, artists: artists.map(({ name, email }) => ({ name, email })), images, service_charge: serviceCharge, default_price: defaultPrice }, initial?.id);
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
      {artists.map((artist, index) => <div key={artist.key} className="grid gap-2 rounded-md border p-3 sm:grid-cols-2">
        <label>Nombre<input value={artist.name} onChange={(e) => { const name = e.target.value; setArtists((current) => updateArtistRow(current, artist.key, { name })); }} className="mt-1 w-full rounded-md border px-3 py-2" {...errorOf(`artists.${index}.name`)} />{errorText(`artists.${index}.name`)}</label>
        <label>Correo para avisos, opcional<input type="email" value={artist.email} onChange={(e) => { const email = e.target.value; setArtists((current) => updateArtistRow(current, artist.key, { email })); }} className="mt-1 w-full rounded-md border px-3 py-2" {...errorOf(`artists.${index}.email`)} />{errorText(`artists.${index}.email`)}</label>
        {errorText(`artists.${index}`)}
        {artist.isNew && <Button type="button" variant="outline" className="sm:col-span-2" aria-label={`Cancelar artista nuevo ${index + 1}`} onClick={() => cancelArtist(artist.key)}>Cancelar esta fila</Button>}
      </div>)}
      {errorText("artists")}
      <Button type="button" variant="outline" onClick={() => { const key = `new-${nextArtistId.current++}`; setArtists((current) => addArtistRow(current, key)); }}>Agregar artista</Button>
    </fieldset>
    <label className="block space-y-1 font-medium">Imágenes, una URL por línea
      <textarea rows={3} value={imageText} onChange={(e) => setImageText(e.target.value)} className="w-full rounded-md border px-3 py-2" aria-invalid={imageLines.length > 0} aria-describedby={imageLines.length > 0 ? "images-error" : undefined} />
      {imageLines.length > 0 && <span id="images-error" className="block text-sm text-destructive">{imageLines.map((line) => <span key={line} className="block">{line}</span>)}</span>}
    </label>
      </div>
    </section>
    <section className="workspace-editor-panel" aria-labelledby="editor-sales-title">
      <div className="workspace-editor-panel-heading"><span>03</span><div><p className="workspace-eyebrow">VENTA DE ENTRADAS</p><h2 id="editor-sales-title">Precio y cargo de servicio</h2><p>Definí el cargo de servicio y el precio inicial de las funciones.</p></div></div>
      <div className="workspace-editor-fields">
    <label className="block">Cargo de servicio por entrada, en ARS<input type="text" inputMode="decimal" required value={value.service_charge} onChange={(e) => setValue({ ...value, service_charge: e.target.value })} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" {...errorOf("service_charge")} />{errorText("service_charge")}</label>
    <fieldset className="grid gap-4 sm:grid-cols-2"><legend className="font-medium">Precio inicial</legend>
      <label className="block">Precio<input inputMode="decimal" value={value.default_price ?? ""} onChange={(e) => setValue({ ...value, default_price: e.target.value || null })} className="mt-1 block w-full rounded-md border px-3 py-2" {...errorOf("default_price")} /><span className="workspace-field-hint">Opcional, en ARS. Se propone al crear una función; después podés cambiarlo para esa función.</span>{errorText("default_price")}</label>
    </fieldset>
      </div>
    </section>
    {initial && <label className="workspace-editor-active"><input type="checkbox" checked={value.is_active ?? true} onChange={(e) => setValue({ ...value, is_active: e.target.checked })} {...errorOf("is_active")} /><span><strong>Evento activo</strong><small>Al desactivarlo, deja de mostrarse en la cartelera pública.</small>{errorText("is_active")}</span></label>}
    <div className="workspace-editor-submit"><p>{initial ? "Guardá los cambios de la ficha. La publicación se gestiona por separado." : "Se guardará como borrador privado."}</p><Button type="submit" disabled={saving}>{saving ? "Guardando…" : initial ? "Guardar cambios" : "Crear evento"}</Button></div>
  </form>;
}
