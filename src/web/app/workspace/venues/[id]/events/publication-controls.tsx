"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { changePublication } from "./publication-actions";

export type PublicationStatus = { state: "draft" | "scheduled" | "public" | "hidden"; effective_at: string | null; blocked_by: string | null };

export function PublicationControls({ venueId, eventId, performanceId, timezone, status }: { venueId: string; eventId: string; performanceId?: string; timezone: string; status: PublicationStatus }) {
  const router = useRouter();
  const [date, setDate] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const labels = { draft: "Borrador privado", scheduled: "Publicación programada", public: "Público", hidden: "Oculto" };

  async function submit(action: "publish" | "hide", scheduled = false) {
    if (scheduled && !date) { setMessage("Ingresá la fecha y hora de publicación."); return; }
    setSaving(true); setMessage("");
    const result = await changePublication(venueId, eventId, action, performanceId, scheduled ? date : undefined);
    setSaving(false);
    if (!result.ok) { setMessage(result.fields?.publish_at_local ?? result.message); return; }
    setMessage("Publicación guardada. Estado actualizado desde el servidor.");
    router.refresh();
  }

  return <section className="space-y-3 rounded-md border p-4" aria-label="Estado de publicación">
    <h2 className="font-semibold">Publicación</h2>
    <p role="status">Estado efectivo: <strong>{labels[status.state]}</strong>{status.effective_at ? ` · ${status.state === "scheduled" ? "Programado para" : "Fecha efectiva"}: ${new Date(status.effective_at).toLocaleString("es-AR", { timeZone: timezone })} (${timezone})` : ""}{status.blocked_by ? ` · Bloqueado por ${status.blocked_by === "event" ? "el evento" : status.blocked_by}` : ""}</p>
    {message && <Alert>{message}</Alert>}
    <div className="flex flex-wrap gap-3"><Button type="button" disabled={saving} onClick={() => submit("publish")}>Publicar ahora</Button><Button type="button" variant="outline" disabled={saving} onClick={() => submit("hide")}>Ocultar</Button></div>
    <label className="block">Programar publicación en {timezone}<input type="datetime-local" value={date} onChange={(e) => setDate(e.target.value)} className="mt-1 block w-full rounded-md border px-3 py-2 sm:max-w-xs" /></label>
    <Button type="button" variant="outline" disabled={saving} onClick={() => submit("publish", true)}>Programar</Button>
  </section>;
}
