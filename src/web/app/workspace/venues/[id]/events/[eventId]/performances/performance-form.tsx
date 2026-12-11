"use client";

import { moneyInput, parseMoneyInput } from "@/lib/money";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { savePerformance, type Performance } from "./actions";
import { performanceInput, type PerformanceInput } from "./performance-payload";

export function PerformanceForm({ venueId, eventId, timezone, defaultPrice, minimumCapacity = 1, initial }: { venueId: string; eventId: string; timezone: string; defaultPrice: string | null; minimumCapacity?: number; initial?: Performance }) {
  const router = useRouter();
  const [value, setValue] = useState<PerformanceInput>(initial ? { ...performanceInput(initial), base_price: moneyInput(initial.base_price) } : { starts_at_local: "", sales_open_at_local: null, capacity: Math.max(50, minimumCapacity), base_price: defaultPrice === null ? "" : moneyInput(defaultPrice) });
  const [fields, setFields] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true); setMessage(""); setFields({});
    const result = await savePerformance(venueId, eventId, { ...value, base_price: parseMoneyInput(value.base_price) ?? "" }, initial?.id);
    setSaving(false);
    if (!result.ok) { setMessage(result.message); setFields(result.fields ?? {}); return; }
    router.push(`/workspace/venues/${venueId}/events/${eventId}/performances/${result.id}`);
    router.refresh();
  }

  return <form onSubmit={submit} className="performance-form">
    {message && <Alert>{message}</Alert>}
    <p className="performance-context">Ingresá la fecha y hora en la zona del espacio: <strong>{timezone}</strong>.</p>
    <label>Fecha y hora de la función<input type="datetime-local" required value={value.starts_at_local} onChange={(e) => setValue({ ...value, starts_at_local: e.target.value })} aria-invalid={Boolean(fields.starts_at_local)} />{fields.starts_at_local && <span className="block text-sm text-destructive">{fields.starts_at_local}</span>}</label>
    <label>Apertura de venta (opcional)<input type="datetime-local" value={value.sales_open_at_local ?? ""} onChange={(e) => setValue({ ...value, sales_open_at_local: e.target.value || null })} aria-invalid={Boolean(fields.sales_open_at_local)} /><span className="performance-field-hint">Si la dejás vacía, la venta abre al publicar la función.</span>{fields.sales_open_at_local && <span className="block text-sm text-destructive">{fields.sales_open_at_local}</span>}</label>
    <div className="performance-field-grid">
      <label>Capacidad<input type="number" min={initial && value.capacity === initial.capacity ? Math.min(initial.capacity, minimumCapacity) : minimumCapacity} step="1" required value={value.capacity} onChange={(e) => setValue({ ...value, capacity: Number(e.target.value) })} aria-invalid={Boolean(fields.capacity)} /><span className="performance-field-hint">Cantidad máxima de entradas para esta función. Al cambiarla, el mínimo global es {minimumCapacity}.</span>{fields.capacity && <span className="block text-sm text-destructive">{fields.capacity}</span>}</label>
      <label>Precio base por entrada<input inputMode="decimal" required value={value.base_price} onChange={(e) => setValue({ ...value, base_price: e.target.value })} aria-invalid={Boolean(fields.base_price)} /><span className="performance-field-hint">En ARS. Ejemplo: 5.000,50.</span>{fields.base_price && <span className="block text-sm text-destructive">{fields.base_price}</span>}</label>
    </div>
    <div className="performance-form-footer"><p>{initial ? "Estos cambios no modifican la publicación." : "Se guardará como borrador privado. Después podés publicarla."}</p><Button type="submit" disabled={saving}>{saving ? "Guardando…" : initial ? "Guardar cambios" : "Crear función"}</Button></div>
  </form>;
}
