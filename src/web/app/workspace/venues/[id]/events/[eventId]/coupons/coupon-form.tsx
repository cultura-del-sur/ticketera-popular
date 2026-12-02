"use client";

import { moneyInput, parseMoneyInput } from "@/lib/money";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { saveCoupon, type Coupon, type CouponInput } from "./actions";

const empty: CouponInput = { code: "", kind: "percent", value: 1000, max_ticket_uses: 1, is_active: true };

export function CouponForm({ venueId, eventId, initial }: { venueId: string; eventId: string; initial?: Coupon }) {
  const router = useRouter();
  const [value, setValue] = useState<CouponInput>(initial ? { ...initial, value: typeof initial.value === "string" ? moneyInput(initial.value) : initial.value } : empty);
  const [message, setMessage] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSaving(true); setMessage(""); setFields({});
    const discount = value.kind === "fixed" ? parseMoneyInput(String(value.value)) ?? "" : value.value;
    const result = await saveCoupon(venueId, eventId, { ...value, value: discount }, initial?.id);
    setSaving(false);
    if (!result.ok) { setMessage(result.message); setFields(result.fields ?? {}); return; }
    router.push(`/workspace/venues/${venueId}/events/${eventId}/coupons/${result.id}`);
    router.refresh();
  }

  return <form onSubmit={submit} className="mgmt-form">{message && <Alert>{message}</Alert>}
    <div className="mgmt-form-heading"><span>01</span><div><p className="mgmt-eyebrow">IDENTIFICACIÓN</p><h2>Código y condiciones</h2><p>Completá cómo se aplicará este cupón a cada entrada.</p></div></div>
    <label className="block font-medium">Código de cupón<input required value={value.code} onChange={(e) => setValue({ ...value, code: e.target.value.toUpperCase() })} className="mt-1 block w-full rounded-md border px-3 py-2" aria-invalid={Boolean(fields.code)} />{fields.code && <span className="text-sm text-destructive">{fields.code}</span>}</label>
    <fieldset className="space-y-3"><legend className="font-medium">Descuento</legend><div className="flex gap-4"><label><input type="radio" checked={value.kind === "percent"} onChange={() => setValue({ ...value, kind: "percent", value: 1000 })} /> Porcentaje</label><label><input type="radio" checked={value.kind === "fixed"} onChange={() => setValue({ ...value, kind: "fixed", value: "1" })} /> Importe fijo</label></div><label className="block">{value.kind === "percent" ? "Puntos básicos (10000 = 100 %)" : "Descuento en ARS"}<input type={value.kind === "percent" ? "number" : "text"} inputMode={value.kind === "fixed" ? "decimal" : undefined} min="1" max={value.kind === "percent" ? 10000 : undefined} step="1" required value={value.value} onChange={(e) => setValue({ ...value, value: value.kind === "fixed" ? e.target.value : Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" /></label>{fields.value && <p className="text-sm text-destructive">{fields.value}</p>}</fieldset>
    <label className="block font-medium">Máximo de entradas con este cupón<input type="number" min="1" step="1" required value={value.max_ticket_uses} onChange={(e) => setValue({ ...value, max_ticket_uses: Number(e.target.value) })} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" />{fields.max_ticket_uses && <span className="text-sm text-destructive">{fields.max_ticket_uses}</span>}</label>
    <label className="flex items-center gap-2"><input type="checkbox" checked={value.is_active} onChange={(e) => setValue({ ...value, is_active: e.target.checked })} /> Cupón activo</label>
    <div className="mgmt-form-submit"><span>Los cambios se aplican al guardar.</span><Button type="submit" disabled={saving}>{saving ? "Guardando…" : initial ? "Guardar cambios" : "Crear cupón"}</Button></div>
  </form>;
}
