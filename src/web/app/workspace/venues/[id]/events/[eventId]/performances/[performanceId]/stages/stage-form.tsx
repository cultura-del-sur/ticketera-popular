"use client";

import { moneyInput, parseMoneyInput } from "@/lib/money";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { saveStages, type StageInput, type StageResponse } from "./actions";

const empty: StageInput = { opens_at_local: "", price: "", allocation: 1 };

export function StageForm({ venueId, eventId, performanceId, timezone, capacity, initial }: { venueId: string; eventId: string; performanceId: string; timezone: string; capacity: number; initial: StageResponse }) {
  const router = useRouter();
  const [stages, setStages] = useState<StageInput[]>(initial.stages.map(({ opens_at_local, price, allocation }) => ({ opens_at_local, price: moneyInput(price), allocation })));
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
    const result = await saveStages(venueId, eventId, performanceId, stages.map((stage) => ({ ...stage, price: parseMoneyInput(stage.price) ?? "" })));
    setSaving(false);
    if (!result.ok) { setMessage(result.message); setFields(result.fields ?? {}); return; }
    setAvailability(result.data.availability);
    setMessage("Etapas guardadas.");
    router.refresh();
  }

  return <div className="space-y-6">
    <p role="status" className="performance-context">Estado actual: <strong>{labels[availability.state] ?? availability.state}</strong>{availability.next_opens_at ? ` · Próxima apertura: ${new Date(availability.next_opens_at).toLocaleString("es-AR", { timeZone: timezone })} (hora local del espacio)` : ""}</p>
    <form onSubmit={submit} className="stage-form">
      <p className="performance-stage-intro">Capacidad de la función: <strong>{capacity}</strong>. Ingresá fechas y horas locales del espacio. La suma de entradas asignadas no puede superar la capacidad.</p>
      <p className="performance-context">Para una preventa, usá la primera etapa con su precio y cupo; agregá otra para la venta general. Cada etapa se activa en la fecha indicada y las entradas no vendidas pasan a la etapa vigente.</p>
      {message && <Alert>{message}</Alert>}
      {fields.stages && <p className="text-sm text-destructive">{fields.stages}</p>}
      {stages.map((stage, index) => <fieldset key={index}><legend>Etapa {index + 1}</legend><div className="stage-field-grid">
        <label>Fecha y hora de apertura<input type="datetime-local" required value={stage.opens_at_local} onChange={(e) => update(index, "opens_at_local", e.target.value)} aria-invalid={Boolean(fields[`stages.${index}.opens_at_local`])} />{fields[`stages.${index}.opens_at_local`] && <span className="block text-sm text-destructive">{fields[`stages.${index}.opens_at_local`]}</span>}</label>
        <label>Precio por entrada<input inputMode="decimal" required value={stage.price} onChange={(e) => update(index, "price", e.target.value)} /><span className="performance-field-hint">ARS</span>{fields[`stages.${index}.price`] && <span className="block text-sm text-destructive">{fields[`stages.${index}.price`]}</span>}</label>
        <label>Entradas asignadas<input type="number" min="1" step="1" required value={stage.allocation} onChange={(e) => update(index, "allocation", Number(e.target.value))} />{fields[`stages.${index}.allocation`] && <span className="block text-sm text-destructive">{fields[`stages.${index}.allocation`]}</span>}</label>
        </div><Button type="button" variant="outline" onClick={() => setStages(stages.filter((_, i) => i !== index))}>Quitar etapa {index + 1}</Button>
      </fieldset>)}
      <div className="stage-actions"><Button type="button" variant="outline" onClick={() => setStages([...stages, { ...empty }])}>Agregar etapa</Button><Button type="submit" disabled={saving}>{saving ? "Guardando…" : "Guardar etapas"}</Button></div>
    </form>
  </div>;
}
