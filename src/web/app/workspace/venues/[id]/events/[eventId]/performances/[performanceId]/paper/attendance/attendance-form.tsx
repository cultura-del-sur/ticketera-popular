"use client";

import { useRef, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { type AttendanceStatus, savePaperAttendance } from "./actions";
import { venueNow, venueWallTimeToIso } from "@/lib/venue-time";

export function AttendanceForm({ venueId, eventId, performanceId, initial }: { venueId: string; eventId: string; performanceId: string; initial: AttendanceStatus }) {
  const [state, setState] = useState(initial);
  const [selected, setSelected] = useState<string[]>([]);
  const [entryTime, setEntryTime] = useState(() => venueNow(initial.venue_timezone));
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [rowErrors, setRowErrors] = useState<Record<string, string>>({});
  const key = useRef(crypto.randomUUID());
  const recorded = state.rows.filter((row) => row.admission).length;

  function toggle(id: string) {
    setSelected((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]);
    setRowErrors((current) => { const next = { ...current }; delete next[id]; return next; });
    key.current = crypto.randomUUID();
  }

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const instant = venueWallTimeToIso(entryTime, state.venue_timezone);
    if (!selected.length || selected.length > 100 || !instant) {
      setMessage("Seleccioná entre 1 y 100 entradas e indicá una hora válida y única en la zona del espacio."); return;
    }
    setBusy(true); setMessage("");
    const result = await savePaperAttendance(venueId, eventId, performanceId, {
      idempotency_key: key.current, ticket_ids: selected, actual_entry_at: instant,
    });
    setBusy(false);
    if (!result.ok) { setMessage(result.message); return; }
    const errors: Record<string, string> = {};
    const confirmed = new Map(result.data.outcomes.filter((item) => item.result === "saved" || item.result === "already_recorded").map((item) => [item.ticket_id, item]));
    for (const item of result.data.outcomes) {
      if (item.result === "invalid") errors[item.ticket_id] = "La marca no pertenece a esta lista.";
      if (item.result === "duplicate_in_batch") errors[item.ticket_id] = "La marca se repitió en este envío.";
    }
    setRowErrors(errors);
    setState((previous) => ({ ...previous, rows: previous.rows.map((row) => {
      const outcome = confirmed.get(row.ticket_id);
      if (!outcome || row.admission || !outcome.admission_id || !outcome.admitted_at || !outcome.recorded_at || !outcome.recorded_by) return row;
      return { ...row, admission: { id: outcome.admission_id, admitted_at: outcome.admitted_at, recorded_at: outcome.recorded_at, recorded_by: outcome.recorded_by } };
    }) }));
    setSelected((current) => current.filter((id) => !confirmed.has(id)));
    key.current = crypto.randomUUID();
    setMessage(`${result.data.outcomes.filter((item) => item.result === "saved").length} ingreso(s) guardado(s). Revisá las marcas señaladas si las hay.`);
  }

  return <form onSubmit={save} className="space-y-5"><label className="block font-medium">Hora real de ingreso de estas marcas ({state.venue_timezone})<input type="datetime-local" required disabled={busy} value={entryTime} onChange={(event) => { setEntryTime(event.target.value); key.current = crypto.randomUUID(); }} className="mt-1 block rounded-md border px-3 py-2" /></label><p role="status">{recorded} de {state.rows.length} marcas registradas. {selected.length} seleccionadas sin guardar.</p>{message && <Alert>{message}</Alert>}<ul className="space-y-2">{state.rows.map((row) => <li key={row.ticket_id} className="rounded-md border p-3"><label className="flex items-start gap-3"><input type="checkbox" className="mt-1" checked={selected.includes(row.ticket_id)} disabled={busy || Boolean(row.admission)} onChange={() => toggle(row.ticket_id)} /><span><strong>{row.human_code}</strong> · {row.buyer_name} · Entrada {row.position} de {row.order_quantity}<br /><span className="text-sm">{row.admission ? `Registrada: ingreso ${new Date(row.admission.admitted_at).toLocaleString("es-AR", { timeZone: state.venue_timezone })} por ${row.admission.recorded_by}` : selected.includes(row.ticket_id) ? "Seleccionada, aún sin guardar" : "Sin registrar"}</span></span></label>{rowErrors[row.ticket_id] && <p role="alert" className="mt-2 text-sm text-destructive">{rowErrors[row.ticket_id]}</p>}</li>)}</ul><Button type="submit" disabled={busy || selected.length === 0}>{busy ? "Guardando…" : "Guardar marcas seleccionadas"}</Button></form>;
}
