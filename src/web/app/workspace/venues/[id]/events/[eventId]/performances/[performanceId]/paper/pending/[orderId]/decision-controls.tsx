"use client";

import { useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { type CaseStatus, recordPendingDecision, refreshPendingCase } from "./actions";

const paymentLabels: Record<string, string> = { unknown: "Sin confirmar", pending: "Pendiente", failed: "Fallido", approved: "Aprobado" };
const orderLabels: Record<string, string> = { held: "Reserva vigente", expired: "Reserva vencida", issued: "Entradas emitidas", paid_unfulfilled: "Pago aprobado sin entradas" };
const providerLabels: Record<string, string> = { created: "Creado", processing: "En proceso", action_required: "Requiere acción", processed: "Procesado", failed: "Fallido", canceled: "Cancelado", refunded: "Reembolsado" };
function label(value: string, choices: Record<string, string>) { return choices[value] ?? "Estado por revisar"; }

export function DecisionControls({ venueId, eventId, performanceId, orderId, initial }: { venueId: string; eventId: string; performanceId: string; orderId: string; initial: CaseStatus }) {
  const [state, setState] = useState(initial);
  const [choice, setChoice] = useState<"admit" | "deny">("deny");
  const [quantity, setQuantity] = useState(0);
  const [context, setContext] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const key = useRef(crypto.randomUUID());
  const entered = state.decisions.reduce((total, item) => total + (item.actual_admission?.quantity ?? 0), 0);
  const remaining = Math.max(0, state.quantity - entered);

  async function refresh() {
    setBusy(true); setMessage("");
    const result = await refreshPendingCase(venueId, eventId, performanceId, orderId);
    setBusy(false);
    if (!result.ok) { setMessage(result.message); return; }
    setState(result.data);
    setMessage("Estado actual consultado. La lista impresa no cambió.");
  }

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage("");
    const result = await recordPendingDecision(venueId, eventId, performanceId, orderId, {
      idempotency_key: key.current, choice, entered_quantity: choice === "deny" ? 0 : quantity,
      context: context.trim(),
    });
    setBusy(false);
    if (!result.ok) { setMessage(result.message); return; }
    setState((previous) => ({ ...previous, decisions: previous.decisions.some((item) => item.id === result.data.id) ? previous.decisions : [...previous.decisions, result.data] }));
    key.current = crypto.randomUUID();
    setChoice("deny"); setQuantity(0); setContext("");
    setMessage("Decisión registrada. El hecho de ingreso quedó separado del pago.");
  }

  return <div className="space-y-6"><section className="space-y-2 rounded-md border p-4"><h2 className="text-xl font-semibold">Estado del pago</h2><p>En la lista impresa: <strong>{label(state.snapshot_payment_state, paymentLabels)}</strong> · Lista generada: {new Date(state.snapshot_generated_at).toLocaleString("es-AR")}</p><p role="status">Estado actual conocido: <strong>{label(state.current_payment_state, paymentLabels)}</strong> · Pedido: {label(state.current_order_status, orderLabels)}{state.current_provider_status ? ` · Proveedor: ${label(state.current_provider_status, providerLabels)}` : ""}</p><p>{state.current_checked_at ? `Última verificación del proveedor: ${new Date(state.current_checked_at).toLocaleString("es-AR")}` : "Aún no se verificó el estado con el proveedor."}</p><Button type="button" variant="outline" disabled={busy} onClick={refresh}>{busy ? "Consultando…" : "Consultar estado actual"}</Button><p className="text-sm">Esta consulta no modifica la versión impresa de la lista.</p></section>
    {message && <Alert>{message}</Alert>}
    <section className="space-y-4 rounded-md border p-4"><h2 className="text-xl font-semibold">Registrar decisión de puerta</h2><p>El pago pendiente no es una entrada válida. La administración del espacio decide y deja constancia de lo que ocurrió en persona.</p><p>Ingresos reales ya registrados: {entered} de {state.quantity}. Quedan {remaining} posibles ingresos para este pedido.</p><form onSubmit={save} className="space-y-4"><fieldset className="space-y-2"><legend className="font-medium">Decisión</legend><label className="flex gap-2"><input type="radio" name="choice" checked={choice === "deny"} onChange={() => { setChoice("deny"); setQuantity(0); }} />No permitir ingreso</label><label className="flex gap-2"><input type="radio" name="choice" checked={choice === "admit"} onChange={() => setChoice("admit")} />Permitir ingreso</label></fieldset>{choice === "admit" && <label className="block">Cantidad que ingresó realmente (0 a {remaining})<input type="number" min="0" max={remaining} step="1" required value={quantity} onChange={(event) => setQuantity(Number(event.target.value))} className="mt-1 block w-32 rounded-md border px-3 py-2" /></label>}<label className="block">Contexto de la decisión<textarea required minLength={3} maxLength={1000} value={context} onChange={(event) => setContext(event.target.value)} className="mt-1 block w-full rounded-md border px-3 py-2" rows={3} /></label><Button type="submit" disabled={busy}>{choice === "admit" ? "Guardar decisión e ingreso real" : "Guardar decisión"}</Button></form></section>
    <section className="space-y-3"><h2 className="text-xl font-semibold">Historial de decisiones</h2>{state.decisions.length === 0 ? <p>Todavía no hay decisiones registradas.</p> : <ul className="space-y-3">{state.decisions.map((item) => <li key={item.id} className="rounded-md border p-4"><p><strong>{item.choice === "admit" ? "Ingreso permitido" : "Ingreso denegado"}</strong> · {new Date(item.decided_at).toLocaleString("es-AR")} · {item.decided_by}</p><p>Pago observado: {label(item.observed_payment_state, paymentLabels)}</p><p>{item.context}</p><p>{item.actual_admission ? `Ingreso real registrado: ${item.actual_admission.quantity} persona(s).` : "No se registró ingreso real."}</p></li>)}</ul>}</section>
  </div>;
}
