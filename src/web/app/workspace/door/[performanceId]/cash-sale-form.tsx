"use client";

import { useEffect, useState, useTransition } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { recordCashSale, type SavedCashSale } from "./cash-sale-action";

function amountMinor(raw: string): number | null {
  const normalized = raw.trim().replace(",", ".");
  if (!/^\d+(?:\.\d{1,2})?$/.test(normalized)) return null;
  const [whole, fraction = ""] = normalized.split(".");
  const minor = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  return Number.isSafeInteger(minor) && minor > 0 ? minor : null;
}

function money(minor: number) { return `ARS ${(minor / 100).toFixed(2)}`; }

export function CashSaleForm({ performanceId, venueTimezone, recent }: { performanceId: string; venueTimezone: string; recent: SavedCashSale[] }) {
  const storageKey = `cash-sale-draft:${performanceId}`;
  const [key, setKey] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [amount, setAmount] = useState("");
  const [message, setMessage] = useState("");
  const [uncertain, setUncertain] = useState(false);
  const [saved, setSaved] = useState<SavedCashSale | null>(null);
  const [pending, startTransition] = useTransition();
  useEffect(() => {
    try {
      const draft = JSON.parse(sessionStorage.getItem(storageKey) ?? "null");
      if (draft && typeof draft.key === "string" && typeof draft.quantity === "string" && typeof draft.amount === "string") {
        setKey(draft.key); setQuantity(draft.quantity); setAmount(draft.amount);
        setUncertain(draft.uncertain === true);
      } else setKey(crypto.randomUUID());
    } catch { setKey(crypto.randomUUID()); }
  }, [storageKey]);
  useEffect(() => {
    if (key) sessionStorage.setItem(storageKey, JSON.stringify({ key, quantity, amount, uncertain }));
  }, [storageKey, key, quantity, amount, uncertain]);

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsedQuantity = Number(quantity);
    const minor = amountMinor(amount);
    if (!Number.isSafeInteger(parsedQuantity) || parsedQuantity <= 0 || minor === null) {
      setMessage("Ingresá una cantidad positiva y un importe válido en pesos y centavos."); return;
    }
    setMessage("");
    startTransition(async () => {
      const result = await recordCashSale(performanceId, {
        idempotency_key: key, quantity: parsedQuantity, collected_minor: minor,
      });
      if (!result.ok) {
        setUncertain(result.retryable);
        setMessage(result.retryable ? `${result.message} Conservamos esta clave y los datos.` : result.message);
        return;
      }
      setSaved(result.sale);
      setUncertain(false);
      setMessage("Venta e ingresos guardados.");
      setKey(crypto.randomUUID()); setQuantity("1"); setAmount("");
    });
  }

  return <div className="space-y-5">
    <form onSubmit={submit} className="space-y-3 rounded-md border p-5">
      <p className="text-sm">Registrá el total cobrado. Cada entrada queda ingresada en el mismo guardado, sin QR ni marca en papel.</p>
      <div className="flex flex-wrap gap-3"><label className="block font-medium">Cantidad de entradas<input type="number" min="1" step="1" required disabled={pending || uncertain} value={quantity} onChange={(event) => setQuantity(event.target.value)} className="mt-1 block min-h-11 w-32 rounded-md border px-3" /></label>
        <label className="block font-medium">Total cobrado en efectivo (ARS)<input inputMode="decimal" required placeholder="0,00" disabled={pending || uncertain} value={amount} onChange={(event) => setAmount(event.target.value)} className="mt-1 block min-h-11 w-44 rounded-md border px-3" /></label></div>
      <Button type="submit" disabled={pending || !key}>{pending ? "Guardando…" : uncertain ? "Reintentar el mismo guardado" : "Confirmar venta e ingresos"}</Button>
      {pending && <p role="status">Esperando confirmación del servidor. No vuelvas a cobrar.</p>}
      {uncertain && <Alert>El resultado todavía no está confirmado. Conservamos los importes y la clave; reintentá este mismo guardado antes de iniciar otra venta.</Alert>}
      {message && <p role="status">{message}</p>}
    </form>
    {saved && <Alert>Guardado: {saved.quantity} entrada{saved.quantity === 1 ? "" : "s"} ingresada{saved.quantity === 1 ? "" : "s"} · {money(saved.collected_minor)} · referencia {saved.id}. No se requiere QR.</Alert>}
    {recent.length > 0 && <section className="space-y-2"><h3 className="font-semibold">Últimas ventas en efectivo de esta función</h3><ul className="space-y-2">{recent.map((sale) => <li key={sale.id} className="rounded-md border p-3"><p>{sale.quantity} entrada{sale.quantity === 1 ? "" : "s"} · {money(sale.collected_minor)}</p><p className="text-sm">Guardado: {new Date(sale.recorded_at).toLocaleString("es-AR", { timeZone: venueTimezone })} ({venueTimezone}) · referencia {sale.id}</p></li>)}</ul></section>}
  </div>;
}
