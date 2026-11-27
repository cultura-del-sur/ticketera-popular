"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { changePublication } from "./publication-actions";
import "./publication-controls.css";

export type PublicationStatus = { state: "draft" | "scheduled" | "public" | "hidden"; effective_at: string | null; blocked_by: string | null };

export function PublicationControls({ venueId, eventId, performanceId, timezone, status, isActive = true }: {
  venueId: string; eventId: string; performanceId?: string; timezone: string; status: PublicationStatus; isActive?: boolean;
}) {
  const router = useRouter();
  const [date, setDate] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [confirmHide, setConfirmHide] = useState(false);
  const isPerformance = Boolean(performanceId);
  const subject = isPerformance ? "función" : "evento";
  const subjectWithArticle = `${isPerformance ? "la" : "el"} ${subject}`;
  const subjectWithArticleCap = `${isPerformance ? "La" : "El"} ${subject}`;
  const publicAdjective = isPerformance ? "pública" : "público";
  const privateAdjective = isPerformance ? "privada" : "privado";
  const hiddenAdjective = isPerformance ? "oculta" : "oculto";
  const republish = isPerformance ? "publicarla" : "publicarlo";
  const blocked = status.blocked_by === "event";
  const canPublish = isActive && !blocked;
  const published = status.state === "public";
  const scheduled = status.state === "scheduled";
  const labels = isPerformance
    ? { draft: "Borrador privado", scheduled: "Programada", public: "Publicada", hidden: "Oculta" }
    : { draft: "Borrador privado", scheduled: "Programado", public: "Publicado", hidden: "Oculto" };
  const statusDescription = blocked
    ? "La función está oculta porque el evento no está publicado. Publicá primero el evento."
    : !isActive
      ? "Este evento está desactivado. Activá el evento en la ficha y guardá los cambios antes de publicarlo."
      : published
        ? isPerformance
          ? "La función puede verse en la página pública del evento. La venta de entradas depende de sus etapas y disponibilidad."
          : "La ficha del evento se ve en la cartelera. Las funciones se publican por separado."
        : scheduled
          ? `${subjectWithArticleCap} se hará ${publicAdjective} automáticamente en la fecha indicada. Hasta entonces sigue ${privateAdjective}.`
          : status.state === "hidden"
            ? `${subjectWithArticleCap} no aparece públicamente. Podés volver a ${republish} cuando quieras.`
            : `${subjectWithArticleCap} solo es visible para personas con acceso al espacio.`;
  const effectiveDate = status.effective_at && !blocked ? new Intl.DateTimeFormat("es-AR", {
    dateStyle: "long", timeStyle: "short", timeZone: timezone,
  }).format(new Date(status.effective_at)) : null;
  const dateLabel = scheduled ? "Se publicará el" : published ? isPerformance ? "Publicada el" : "Publicado el" : isPerformance ? "Oculta desde" : "Oculto desde";

  async function submit(action: "publish" | "hide", schedule = false) {
    if (schedule && !date) { setMessage("Elegí una fecha y hora para programar la publicación."); return; }
    setSaving(true);
    setMessage("");
    try {
      const result = await changePublication(venueId, eventId, action, performanceId, schedule ? date : undefined);
      if (!result.ok) { setMessage(result.fields?.publish_at_local ?? result.fields?.stages ?? result.fields?.is_active ?? result.message); return; }
      setMessage(action === "hide"
        ? `${subjectWithArticleCap} quedó ${hiddenAdjective}. Podés volver a ${republish} cuando quieras.`
        : schedule
          ? "Publicación programada. Se activará automáticamente en la fecha indicada."
          : `${subjectWithArticleCap} quedó ${isPerformance ? "publicada" : "publicado"}.`);
      setDate("");
      setConfirmHide(false);
      router.refresh();
    } catch {
      setMessage("No pudimos confirmar el cambio de publicación. Revisá el estado y reintentá.");
    } finally {
      setSaving(false);
    }
  }

  return <section className="publication-controls" aria-label={`Publicación de ${subjectWithArticle}`}>
    <p className="publication-eyebrow">VISIBILIDAD</p>
    <h2>Publicación</h2>
    <p className="publication-status-line" role="status">Estado de {isPerformance ? "la función" : "la ficha"} <strong className="publication-status-badge" data-state={status.state}>{labels[status.state]}</strong></p>
    {effectiveDate && <p className="publication-effective">{dateLabel} {effectiveDate} <span>· hora local del espacio</span></p>}
    <p className="publication-description">{statusDescription}</p>
    {isPerformance && canPublish && !published && <p className="publication-description">Antes de publicarla, configurá al menos una <a className="publication-stage-link" href={`/workspace/venues/${venueId}/events/${eventId}/performances/${performanceId}/stages`}>etapa de venta</a>.</p>}
    {message && <Alert role="status">{message}</Alert>}
    {canPublish && !published && <div className="publication-immediate"><p className="publication-action-title">¿Querés que se vea ahora?</p><Button className="publication-primary" type="button" disabled={saving} onClick={() => void submit("publish")}>Publicar {subject} ahora</Button></div>}
    {canPublish && !published && <details className="publication-secondary"><summary>{scheduled ? "Cambiar fecha programada" : "Prefiero publicar más adelante"}</summary><div><p>Elegí cuándo querés que {subjectWithArticle} se haga {publicAdjective}. Usá la hora local del espacio.</p><label>Fecha y hora de publicación<input type="datetime-local" value={date} onChange={(event) => setDate(event.target.value)} /></label><Button type="button" variant="outline" disabled={saving || !date} onClick={() => void submit("publish", true)}>{scheduled ? "Guardar nueva fecha" : "Programar publicación"}</Button></div></details>}
    {(published || scheduled) && !blocked && <details className="publication-secondary publication-hide"><summary>{scheduled ? "Cancelar publicación programada" : `Ocultar ${subject}`}</summary><div><p>{scheduled ? `${subjectWithArticleCap} quedará ${hiddenAdjective} y no se publicará en la fecha prevista.` : `${subjectWithArticleCap} dejará de aparecer públicamente. Podés volver a ${republish} más adelante.`}</p><label className="publication-confirm"><input type="checkbox" checked={confirmHide} onChange={(event) => setConfirmHide(event.target.checked)} />Confirmo que quiero {scheduled ? "cancelar la programación y ocultar" : "ocultar"} {isPerformance ? "esta función" : "este evento"}.</label><Button type="button" variant="outline" disabled={saving || !confirmHide} onClick={() => void submit("hide")}>{scheduled ? "Cancelar y ocultar" : `Ocultar ${subject}`}</Button></div></details>}
  </section>;
}
