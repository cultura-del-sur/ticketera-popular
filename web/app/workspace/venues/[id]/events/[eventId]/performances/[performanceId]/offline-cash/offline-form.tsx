"use client";

import { useEffect, useState, useTransition } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { recordOfflineSale, type OfflineSale } from "./actions";

function minor(raw: string): number | null {
  const value = raw.trim().replace(",", ".");
  if (!/^\d+(?:\.\d{1,2})?$/.test(value)) return null;
  const [whole, fraction = ""] = value.split(".");
  const result = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  return Number.isSafeInteger(result) && result > 0 ? result : null;
}

export function OfflineForm({ venueId, eventId, performanceId, performanceDay, venueTimezone, recent }: {
  venueId: string; eventId: string; performanceId: string; performanceDay: string;
  venueTimezone: string; recent: OfflineSale[];
}) {
  const storageKey = `offline-cash-draft:${performanceId}`;
  const [key, setKey] = useState("");
  const [day, setDay] = useState(performanceDay);
  const [quantity, setQuantity] = useState("1");
  const [amount, setAmount] = useState("");
  const [uncertain, setUncertain] = useState(false);
  const [message, setMessage] = useState("");
  const [saved, setSaved] = useState<OfflineSale | null>(null);
  const [pending, startTransition] = useTransition();
  useEffect(() => {
    try {
      const draft = JSON.parse(localStorage.getItem(storageKey) ?? "null");
      if (draft && typeof draft.key === "string" && typeof draft.quantity === "string" &&
          typeof draft.amount === "string" && typeof draft.day === "string") {
        setKey(draft.key); setQuantity(draft.quantity); setAmount(draft.amount); setDay(draft.day);
        setUncertain(draft.uncertain === true);
      } else setKey(crypto.randomUUID());
    } catch { setKey(crypto.randomUUID()); }
  }, [storageKey]);
  useEffect(() => {
    if (key) localStorage.setItem(storageKey, JSON.stringify({ key, quantity, amount, day, uncertain }));
  }, [storageKey, key, quantity, amount, day, uncertain]);
  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const count = Number(quantity);
    const collected = minor(amount);
    if (!Number.isSafeInteger(count) || count <= 0 || collected === null || collected < count || day !== performanceDay) {
      setMessage("Revisá la fecha de la función, la cantidad y el total en pesos y centavos."); return;
    }
    setMessage("");
    startTransition(async () => {
      const result = await recordOfflineSale(venueId, eventId, performanceId, {
        idempotency_key: key, quantity: count, collected_minor: collected, occurred_on: day,
      });
      if (!result.ok) {
        setUncertain(result.retryable);
        setMessage(result.retryable ? `${result.message} Conservamos la clave y los datos.` : result.message);
        return;
      }
      setSaved(result.sale); setUncertain(false); setMessage("Registro histórico guardado.");
      setKey(crypto.randomUUID()); setQuantity("1"); setAmount(""); setDay(performanceDay);
    });
  }
  return <div className="space-y-5">
    <form onSubmit={submit} className="space-y-4 rounded-md border p-5">
      <p>Registrá efectivo ya cobrado e ingresos ya decididos presencialmente durante una falta de conexión. Esta carga no realiza una nueva admisión ni identifica quién tomó esa decisión.</p>
      <p className="text-sm">Fecha real local de la función: {performanceDay} ({venueTimezone}). La fecha y hora de carga se guardan por separado.</p>
      <div className="flex flex-wrap gap-3"><label className="block font-medium">Fecha real declarada<input type="date" required value={day} disabled={pending || uncertain} onChange={event => setDay(event.target.value)} className="mt-1 block min-h-11 rounded-md border px-3" /></label><label className="block font-medium">Cantidad de ingresos<input type="number" min="1" step="1" required value={quantity} disabled={pending || uncertain} onChange={event => setQuantity(event.target.value)} className="mt-1 block min-h-11 w-32 rounded-md border px-3" /></label><label className="block font-medium">Total cobrado (ARS)<input inputMode="decimal" required value={amount} disabled={pending || uncertain} onChange={event => setAmount(event.target.value)} className="mt-1 block min-h-11 w-44 rounded-md border px-3" /></label></div>
      <Button type="submit" disabled={pending || !key}>{pending ? "Guardando…" : uncertain ? "Reintentar el mismo registro" : "Guardar registro histórico"}</Button>
      {pending && <p role="status">Esperando confirmación del servidor.</p>}
      {uncertain && <Alert>El resultado es incierto. Conservamos los datos y la clave. Reintentá el mismo registro antes de iniciar otro.</Alert>}
      {message && <p role="status">{message}</p>}
    </form>
    {saved && <Alert>Guardado: referencia {saved.id} · {saved.quantity} ingresos · ARS {(saved.collected_minor / 100).toFixed(2)}. {saved.warning && `Advertencia: el registro supera la capacidad configurada por ${saved.warning.over_capacity_by}. Se guardó como hecho histórico; no implica que el sistema haya decidido la admisión.`}</Alert>}
    {recent.length > 0 && <section className="space-y-2"><h2 className="font-semibold">Últimos registros offline</h2><ul className="space-y-2">{recent.map(sale => <li key={sale.id} className="rounded-md border p-3">Fecha real {sale.occurred_on} · {sale.quantity} ingresos · ARS {(sale.collected_minor / 100).toFixed(2)} · cargado {new Date(sale.recorded_at).toLocaleString("es-AR", { timeZone: venueTimezone })} · referencia {sale.id}{sale.warning && ` · sobrecupo registrado: ${sale.warning.over_capacity_by}`}</li>)}</ul></section>}
  </div>;
}
