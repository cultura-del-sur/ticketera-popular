"use client";

import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { admitDoorTicket, type AdmissionResult } from "./admit-action";

export type DoorTicket = { ticket_id: string; human_code: string; buyer_name: string; performance_id: string; status: "unused" | "admitted" | "pending_payment" | "invalid"; admitted_at: string | null };

const statusLabels: Record<DoorTicket["status"], string> = {
  unused: "Sin ingresar", admitted: "Ya ingresó", pending_payment: "Pago pendiente", invalid: "Entrada inválida",
};

function formatTime(value: string) {
  return new Date(value).toLocaleString("es-AR");
}

export function DoorDesk({ performanceId, tickets }: { performanceId: string; tickets: DoorTicket[] }) {
  const [activeTicket, setActiveTicket] = useState<string | null>(null);
  const [outcomes, setOutcomes] = useState<Record<string, AdmissionResult>>({});
  const [localStatuses, setLocalStatuses] = useState<Record<string, DoorTicket["status"]>>({});

  async function confirm(ticket: DoorTicket) {
    setActiveTicket(ticket.ticket_id);
    let result: AdmissionResult;
    try { result = await admitDoorTicket(performanceId, ticket.human_code); }
    catch { result = { ok: false, code: "unconfirmed", message: "No pudimos conectar. Reintentá con esta misma entrada." }; }
    setOutcomes((previous) => ({ ...previous, [ticket.ticket_id]: result }));
    if (result.ok) setLocalStatuses((previous) => ({ ...previous, [ticket.ticket_id]: "admitted" }));
    setActiveTicket(null);
  }

  return <ul className="space-y-4">{tickets.map((ticket) => {
    const outcome = outcomes[ticket.ticket_id];
    const status = localStatuses[ticket.ticket_id] ?? ticket.status;
    return <li key={ticket.ticket_id} className="space-y-3 rounded-md border p-4"><p className="font-medium">{ticket.buyer_name}</p><p>Entrada <strong className="select-all font-mono text-xl tracking-wider">{ticket.human_code}</strong></p><p>Estado: {statusLabels[status]}{ticket.admitted_at && !outcome ? ` · ${formatTime(ticket.admitted_at)}` : ""}</p>
      {outcome?.ok && <Alert>{outcome.result === "admitted" ? "Ingreso confirmado" : "Esta entrada ya había ingresado"} · {formatTime(outcome.admitted_at)}.{outcome.result === "already_admitted" && <> Compró {outcome.buyer_name}; pedido de {outcome.order_ticket_count} entradas.</>}</Alert>}
      {outcome && !outcome.ok && <Alert role="status"><strong>Sin confirmar.</strong> {outcome.message} La entrada sigue visible para reintentar.</Alert>}
      <Button type="button" disabled={activeTicket !== null} onClick={() => confirm(ticket)}>{activeTicket === ticket.ticket_id ? "Confirmando…" : status === "admitted" ? "Verificar ingreso" : "Confirmar ingreso"}</Button>
    </li>;
  })}</ul>;
}
