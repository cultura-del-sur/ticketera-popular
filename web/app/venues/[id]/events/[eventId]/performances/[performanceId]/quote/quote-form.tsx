"use client";

import { useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { money } from "@/lib/public-offers";
import { requestQuote, validateQuote, type Quote } from "./actions";

export function QuoteForm({ performanceId, maxQuantity }: { performanceId: string; maxQuantity: number }) {
  const [quantity, setQuantity] = useState(1);
  const [quote, setQuote] = useState<Quote | null>(null);
  const [message, setMessage] = useState("");
  const [checking, setChecking] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [couponCode, setCouponCode] = useState("");
  const requestVersion = useRef(0);

  async function recalculate(next: number) {
    const version = ++requestVersion.current;
    setQuantity(next); setConfirmed(false); setQuote(null); setMessage("");
    if (!Number.isInteger(next) || next < 1 || next > maxQuantity) return;
    setChecking(true);
    const result = await requestQuote(performanceId, next, couponCode.trim().toUpperCase());
    if (version !== requestVersion.current) return;
    setChecking(false);
    if (!result.ok) { setMessage(result.message); return; }
    setQuote(result.quote);
  }

  async function continueReview() {
    if (!quote) return;
    const version = requestVersion.current;
    setChecking(true); setMessage("");
    const result = await validateQuote(performanceId, quote.quote_token);
    if (version !== requestVersion.current) return;
    setChecking(false);
    if (!result.ok) {
      setConfirmed(false);
      setQuote(null);
      setMessage("El precio o la disponibilidad cambió. Pedí una nueva cotización para revisarla antes de continuar.");
      return;
    }
    setQuote(result.quote);
    setConfirmed(true);
  }

  return <div className="space-y-5">
    <label className="block font-medium">Cantidad de entradas (máximo {maxQuantity})<input type="number" min="1" max={maxQuantity} step="1" value={quantity} onChange={(e) => recalculate(Number(e.target.value))} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-40" /></label>
    <label className="block font-medium">Código de cupón o invitación, opcional<input value={couponCode} onChange={(e) => { requestVersion.current += 1; setCouponCode(e.target.value.toUpperCase()); setQuote(null); setConfirmed(false); setMessage(""); }} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" /></label>
    {message && <Alert>{message}</Alert>}
    {checking && <p role="status">Verificando precio y disponibilidad…</p>}
    {!quote && !checking && <Button type="button" onClick={() => recalculate(quantity)}>Consultar precio</Button>}
    {quote && <section aria-label="Desglose de precio" className="rounded-md border p-4"><h2 className="text-lg font-semibold">Desglose de precio</h2><dl className="mt-3 grid grid-cols-[1fr_auto] gap-x-4 gap-y-2"><dt>Precio original por entrada</dt><dd>{money(quote.unit_original_price_minor)}</dd><dt>Cantidad</dt><dd>{quote.quantity}</dd><dt>Precio original de entradas</dt><dd>{money(quote.original_price_minor)}</dd><dt>Descuento{quote.coupon_code ? ` (${quote.coupon_code})` : ""}</dt><dd>{money(quote.discount_minor)}</dd><dt>Cargo de servicio</dt><dd>{money(quote.service_fee_minor)}</dd><dt className="border-t pt-2 text-lg font-bold">Total</dt><dd className="border-t pt-2 text-lg font-bold" aria-live="polite">{money(quote.total_minor)}</dd></dl>{!quote.payment_required && <p className="mt-3 font-medium">Invitación gratuita: no se necesita pago.</p>}</section>}
    {quote && !confirmed && <Button type="button" disabled={checking} onClick={continueReview}>Verificar precio antes de continuar</Button>}
    {confirmed && <Alert>Precio verificado. Revisá el total; la reserva todavía no está habilitada.</Alert>}
  </div>;
}
