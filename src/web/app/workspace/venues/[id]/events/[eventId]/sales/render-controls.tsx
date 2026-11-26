"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { markPerformanceRendered } from "./render-action";

type Performance = { id: string; starts_at: string; rendered_at: string | null };

export function RenderControls({ venueId, eventId, performances, timezone }: {
  venueId: string; eventId: string; performances: Performance[]; timezone: string;
}) {
  const router = useRouter();
  const [saving, setSaving] = useState<string | null>(null);
  const [error, setError] = useState("");
  async function mark(performance: Performance) {
    const date = new Date(performance.starts_at).toLocaleString("es-AR", { timeZone: timezone });
    if (!window.confirm(`Confirmá que se realizó la función del ${date} (${performance.id}). Esta acción registra su estado, no un pago.`)) return;
    setSaving(performance.id); setError("");
    const result = await markPerformanceRendered(venueId, eventId, performance.id);
    setSaving(null);
    if (!result.ok) { setError(result.message); return; }
    router.refresh();
  }
  return <section className="space-y-3 rounded-md border p-4" aria-label="Marcar funciones realizadas">
    <h2 className="text-lg font-semibold">Funciones realizadas</h2>
    <p>Confirmá cada función después de verificarla con el espacio. Esta marca no registra pagos ni recibos.</p>
    {error && <Alert role="status">{error} El estado anterior sigue visible; podés reintentar.</Alert>}
    {performances.length === 0 ? <p>No hay funciones para marcar.</p> : <ul className="space-y-3">{performances.map((performance) => <li key={performance.id} className="flex flex-wrap items-center justify-between gap-3 rounded-md border p-3"><span>{new Date(performance.starts_at).toLocaleString("es-AR", { timeZone: timezone })}</span>{performance.rendered_at ? <span>Realizada</span> : new Date(performance.starts_at).getTime() > Date.now() ? <span>Aún no comenzó</span> : <Button type="button" disabled={saving !== null} onClick={() => mark(performance)}>{saving === performance.id ? "Guardando…" : "Marcar realizada"}</Button>}</li>)}</ul>}
  </section>;
}
