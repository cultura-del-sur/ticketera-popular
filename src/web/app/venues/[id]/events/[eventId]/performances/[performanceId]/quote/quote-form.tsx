"use client";

import { money } from "@/lib/money";
import { useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

import { requestQuote, validateQuote, type Quote } from "./actions";
import { reserveOrder, type HeldOrder } from "./reserve-action";
import { confirmInvitation, type IssuedTicket } from "./confirm-invitation-action";
import { startPayment } from "./start-payment-action";

export function QuoteForm({ performanceId, maxQuantity }: { performanceId: string; maxQuantity: number }) {
  const [quantity, setQuantity] = useState(1);
  const [quote, setQuote] = useState<Quote | null>(null);
  const [message, setMessage] = useState("");
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [couponCode, setCouponCode] = useState("");
  const [buyerName, setBuyerName] = useState("");
  const [buyerEmail, setBuyerEmail] = useState("");
  const [order, setOrder] = useState<HeldOrder | null>(null);
  const [tickets, setTickets] = useState<IssuedTicket[]>([]);
  const requestVersion = useRef(0);
  const reservationKey = useRef<string | null>(null);

  async function recalculate(next: number, code = couponCode) {
    const version = ++requestVersion.current;
    setQuantity(next); setConfirmed(false); setQuote(null); setOrder(null); setTickets([]); setMessage(""); setErrorCode(null); reservationKey.current = null;
    if (!Number.isInteger(next) || next < 1 || next > maxQuantity) {
      setChecking(false);
      if (next > maxQuantity) setMessage(`El máximo por pedido es ${maxQuantity} entradas.`);
      return;
    }
    setChecking(true);
    const result = await requestQuote(performanceId, next, code.trim().toUpperCase());
    if (version !== requestVersion.current) return;
    setChecking(false);
    if (!result.ok) { setErrorCode(result.code); setMessage(result.message); return; }
    setQuote(result.quote);
  }

  function changeQuantity(event: React.ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    // A number input keeps "01" when React compares it numerically with 1.
    input.value = input.value.replace(/^0+(?=\d)/, "");
    void recalculate(Number(input.value));
  }

  async function continueReview() {
    if (!quote) return;
    const version = requestVersion.current;
    setChecking(true); setMessage(""); setErrorCode(null);
    const result = await validateQuote(performanceId, quote.quote_token);
    if (version !== requestVersion.current) return;
    setChecking(false);
    if (!result.ok) {
      setConfirmed(false);
      setQuote(null);
      setErrorCode(result.code);
      setMessage(result.code === "quote_changed" && !result.message.includes("máximo")
        ? "La disponibilidad, el precio o el cupón cambió. Pedí una nueva cotización para revisarla antes de continuar."
        : result.message);
      return;
    }
    setQuote(result.quote);
    setConfirmed(true);
  }

  async function reserve(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!quote || !confirmed) return;
    if (!reservationKey.current) reservationKey.current = crypto.randomUUID();
    setChecking(true); setMessage(""); setErrorCode(null);
    const result = await reserveOrder(performanceId, quote.quote_token, buyerName.trim(), buyerEmail.trim(), reservationKey.current);
    setChecking(false);
    if (!result.ok) {
      setErrorCode(result.code);
      setMessage(result.message);
      if (["quote_changed", "invalid_quantity", "invalid_coupon", "coupon_exhausted", "offer_unavailable"].includes(result.code)) {
        setQuote(null); setConfirmed(false); reservationKey.current = null;
      }
      return;
    }
    setOrder(result.order);
  }

  async function issueInvitation() {
    if (!order || order.status !== "held" || order.price.payment_required) return;
    setChecking(true); setMessage("");
    const result = await confirmInvitation(order.id);
    setChecking(false);
    if (!result.ok) { setMessage(result.message); return; }
    setTickets(result.tickets);
    setOrder({ ...order, status: "issued" });
  }

  async function pay() {
    if (!order || order.status !== "held" || !order.price.payment_required) return;
    setChecking(true); setMessage("");
    const result = await startPayment(order.id);
    setChecking(false);
    if (!result.ok) { setMessage(result.message); return; }
    window.location.assign(result.redirect_url);
  }

  return <div className="public-quote-form space-y-5">
    <label className="block font-medium">Cantidad de entradas (máximo {maxQuantity} entradas por pedido)<input type="number" min="1" max={maxQuantity} step="1" value={quantity} onChange={changeQuantity} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-40" /></label>
    <label className="block font-medium">Código de cupón o invitación, opcional<input value={couponCode} onChange={(e) => { requestVersion.current += 1; setCouponCode(e.target.value.toUpperCase()); setQuote(null); setConfirmed(false); setOrder(null); setTickets([]); reservationKey.current = null; setMessage(""); setErrorCode(null); }} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" /></label>
    {message && <Alert>{message}</Alert>}
    {errorCode && !quote && !checking && <div className="flex flex-wrap gap-2" aria-label="Opciones para recuperar la cotización"><Button type="button" variant="outline" onClick={() => recalculate(quantity)}>Consultar precio actual</Button>{couponCode && <Button type="button" variant="outline" onClick={() => { setCouponCode(""); recalculate(quantity, ""); }}>Quitar cupón y consultar</Button>}</div>}
    {checking && <p role="status">Verificando precio y disponibilidad…</p>}
    {!quote && !checking && !errorCode && <Button type="button" onClick={() => recalculate(quantity)}>Consultar precio</Button>}
    {quote && <section aria-label="Desglose de precio" className="public-price-breakdown rounded-md border p-4"><h2 className="text-lg font-semibold">Desglose de precio</h2><dl className="mt-3 grid grid-cols-[1fr_auto] gap-x-4 gap-y-2"><dt>Precio original por entrada</dt><dd>{money(quote.unit_original_price)}</dd><dt>Cargo de servicio por entrada</dt><dd>{money(quote.service_charge)}</dd><dt>Cantidad</dt><dd>{quote.quantity}</dd><dt>Precio original de entradas</dt><dd>{money(quote.original_price)}</dd><dt>Descuento{quote.coupon_code ? ` (${quote.coupon_code})` : ""}</dt><dd>{money(quote.discount)}</dd><dt>Cargo de servicio aplicado</dt><dd>{money(quote.service_fee)}</dd><dt className="border-t pt-2 text-lg font-bold">Total</dt><dd className="border-t pt-2 text-lg font-bold" aria-live="polite">{money(quote.total)}</dd></dl>{!quote.payment_required && <p className="mt-3 font-medium">Invitación gratuita: no se necesita pago.</p>}</section>}
    {quote && !confirmed && <Button type="button" disabled={checking} onClick={continueReview}>Verificar precio antes de continuar</Button>}
    {confirmed && quote && !order && <form onSubmit={reserve} className="public-buyer-form space-y-4 rounded-md border p-4"><h2 className="font-semibold">Reservar entradas por 15 minutos</h2><label className="block">Nombre de quien compra<input required value={buyerName} onChange={(e) => setBuyerName(e.target.value)} className="mt-1 block w-full rounded-md border px-3 py-2" /></label><label className="block">Correo para recibir las entradas<input type="email" required value={buyerEmail} onChange={(e) => setBuyerEmail(e.target.value)} className="mt-1 block w-full rounded-md border px-3 py-2" /></label><Button type="submit" disabled={checking}>Reservar {quote.quantity} entrada{quote.quantity === 1 ? "" : "s"}</Button></form>}
    {order?.status === "held" && <Alert>Reserva confirmada: {order.id}. Vence el {new Date(order.expires_at).toLocaleString("es-AR")}. Total reservado: {money(order.price.total)}. Guardá esta referencia.</Alert>}
    {order?.status === "expired" && <Alert>La reserva {order.id} venció. Solicitá una nueva cotización para reservar otra vez. <Button type="button" variant="outline" onClick={() => recalculate(quantity)}>Nueva cotización</Button></Alert>}
    {order?.status === "issued" && <Alert>Invitación confirmada. Se emitieron {tickets.length} entrada{tickets.length === 1 ? "" : "s"}.</Alert>}
    {order?.status === "held" && !order.price.payment_required && tickets.length === 0 && <Button type="button" disabled={checking} onClick={issueInvitation}>Confirmar invitación sin pago</Button>}
    {order?.status === "held" && order.price.payment_required && <Button type="button" disabled={checking} onClick={pay}>Ir a pagar</Button>}
    {tickets.length > 0 && <section className="space-y-3" aria-label="Entradas emitidas"><h2 className="text-xl font-semibold">Tus entradas</h2><p>Guardá estos códigos para la admisión.</p><ul className="grid gap-3 sm:grid-cols-2">{tickets.map((ticket) => <li key={ticket.id} className="rounded-md border p-4"><p className="text-sm">Entrada válida</p><strong className="select-all font-mono text-2xl tracking-wider">{ticket.human_code}</strong></li>)}</ul></section>}
  </div>;
}
