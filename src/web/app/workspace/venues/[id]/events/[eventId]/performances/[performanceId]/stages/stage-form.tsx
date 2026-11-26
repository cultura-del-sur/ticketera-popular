"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { saveStages, type StageInput, type StageResponse } from "./actions";

const empty: StageInput = { opens_at_local: "", price_minor: 0, allocation: 1 };

export function StageForm({ venueId, eventId, performanceId, timezone, capacity, initial }: { venueId: string; eventId: string; performanceId: string; timezone: string; capacity: number; initial: StageResponse }) {
  const router = useRouter();
  const [stages, setStages] = useState<StageInput[]>(initial.stages.map(({ opens_at_local, price_minor, allocation }) => ({ opens_at_local, price_minor, allocation })));
  const [fields, setFields] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [availability, setAvailability] = useState(initial.availability);
  const labels: Record<string, string> = { available: "Venta disponible", paused: "Venta pausada hasta la próxima etapa", not_yet_open: "Venta aún no abierta", exhausted: "Entradas agotadas", not_configured: "Sin etapas configuradas" };

  function update(index: number, field: keyof StageInput, value: string | number) {
    setStages(stages.map((stage, i) => i === index ? { ...stage, [field]: value } : stage));
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSaving(true); setMessage(""); setFields({});
    const result = await saveStages(venueId, eventId, performanceId, stages);
    setSaving(false);
    if (!result.ok) { setMessage(result.message); setFields(result.fields ?? {}); return; }
    setAvailability(result.data.availability);
    setMessage("Etapas guardadas.");
    router.refresh();
  }

  return <div className="space-y-6">
    <p role="status" className="rounded-md border p-4">Estado actual: {labels[availability.state] ?? availability.state}{availability.next_opens_at ? ` · Próxima apertura: ${new Date(availability.next_opens_at).toLocaleString("es-AR", { timeZone: timezone })} (${timezone})` : ""}</p>
    <form onSubmit={submit} className="space-y-5">
      <p>Capacidad de la función: {capacity}. Las aperturas se ingresan en la zona <strong>{timezone}</strong>. La suma de asignaciones no puede superar la capacidad.</p>
      {message && <Alert>{message}</Alert>}
      {fields.stages && <p className="text-sm text-destructive">{fields.stages}</p>}
      {stages.map((stage, index) => <fieldset key={index} className="space-y-3 rounded-md border p-4"><legend className="font-semibold">Etapa {index + 1}</legend>
        <label className="block">Apertura local<input type="datetime-local" required value={stage.opens_at_local} onChange={(e) => update(index, "opens_at_local", e.target.value)} className="mt-1 block w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields[`stages.${index}.opens_at_local`])} />{fields[`stages.${index}.opens_at_local`] && <span className="block text-sm text-destructive">{fields[`stages.${index}.opens_at_local`]}</span>}</label>
        <label className="block">Precio por entrada (centavos ARS)<input type="number" min="1" step="1" required value={stage.price_minor} onChange={(e) => update(index, "price_minor", Number(e.target.value))} className="mt-1 block w-full rounded-md border px-3 py-2" />{fields[`stages.${index}.price_minor`] && <span className="block text-sm text-destructive">{fields[`stages.${index}.price_minor`]}</span>}</label>
        <label className="block">Entradas asignadas<input type="number" min="1" step="1" required value={stage.allocation} onChange={(e) => update(index, "allocation", Number(e.target.value))} className="mt-1 block w-full rounded-md border px-3 py-2" />{fields[`stages.${index}.allocation`] && <span className="block text-sm text-destructive">{fields[`stages.${index}.allocation`]}</span>}</label>
        <Button type="button" variant="outline" onClick={() => setStages(stages.filter((_, i) => i !== index))}>Quitar etapa {index + 1}</Button>
      </fieldset>)}
      <div className="flex flex-wrap gap-3"><Button type="button" variant="outline" onClick={() => setStages([...stages, { ...empty }])}>Agregar etapa</Button><Button type="submit" disabled={saving}>{saving ? "Guardando…" : "Guardar etapas"}</Button></div>
    </form>
  </div>;
}
