"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { savePerformance, type Performance, type PerformanceInput } from "./actions";

export function PerformanceForm({ venueId, eventId, timezone, defaultPrice, initial }: { venueId: string; eventId: string; timezone: string; defaultPrice: number | null; initial?: Performance }) {
  const router = useRouter();
  const [value, setValue] = useState<PerformanceInput>(initial ?? { starts_at_local: "", capacity: 1, base_price_minor: defaultPrice ?? 0 });
  const [fields, setFields] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true); setMessage(""); setFields({});
    const result = await savePerformance(venueId, eventId, value, initial?.id);
    setSaving(false);
    if (!result.ok) { setMessage(result.message); setFields(result.fields ?? {}); return; }
    router.push(`/workspace/venues/${venueId}/events/${eventId}/performances/${result.id}`);
    router.refresh();
  }

  return <form onSubmit={submit} className="space-y-5">
    {message && <Alert>{message}</Alert>}
    <p>Zona horaria del espacio: <strong>{timezone}</strong>. Ingresá la fecha y hora en esa zona.</p>
    <label className="block font-medium">Fecha y hora local<input type="datetime-local" required value={value.starts_at_local} onChange={(e) => setValue({ ...value, starts_at_local: e.target.value })} className="mt-1 block w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields.starts_at_local)} />{fields.starts_at_local && <span className="block text-sm text-destructive">{fields.starts_at_local}</span>}</label>
    <label className="block font-medium">Capacidad<input type="number" min="1" step="1" required value={value.capacity} onChange={(e) => setValue({ ...value, capacity: Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields.capacity)} />{fields.capacity && <span className="block text-sm text-destructive">{fields.capacity}</span>}</label>
    <label className="block font-medium">Precio base por entrada (centavos ARS)<input type="number" min="1" step="1" required value={value.base_price_minor} onChange={(e) => setValue({ ...value, base_price_minor: Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields.base_price_minor)} />{fields.base_price_minor && <span className="block text-sm text-destructive">{fields.base_price_minor}</span>}</label>
    {!initial && <p className="text-sm text-muted-foreground">Esta función se guarda como borrador y se publicará por separado.</p>}
    <Button type="submit" disabled={saving}>{saving ? "Guardando…" : "Guardar función"}</Button>
  </form>;
}
