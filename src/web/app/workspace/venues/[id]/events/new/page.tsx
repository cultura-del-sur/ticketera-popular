import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { apiGet } from "@/lib/api";
import { EventForm } from "../event-form";

export default async function NewEvent({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/events/defaults/`);
  if (!response?.ok) return <main className="mx-auto max-w-3xl p-6"><Alert>No pudimos cargar la configuración del evento. Reintentá actualizando la página.</Alert></main>;
  const defaults = await response.json() as { service_charge: string };
  return <main className="workspace-event-editor-page mx-auto">
    <Link href={`/workspace/venues/${id}/events`} className="workspace-editor-back">← Volver a eventos</Link>
    <header className="workspace-editor-header">
      <div><p className="workspace-eyebrow">PROGRAMACIÓN · NUEVO EVENTO</p><h1>Crear evento<span className="workspace-title-accent">.</span></h1><p>Prepará la ficha que verá tu comunidad. Podés revisar todo antes de publicarla.</p></div>
      <span className="workspace-editor-state">Borrador privado</span>
    </header>
    <div className="workspace-editor-layout">
      <EventForm venueId={id} defaultServiceCharge={defaults.service_charge} />
      <aside className="workspace-editor-aside" aria-label="Cómo se crea el evento">
        <p className="workspace-eyebrow">ANTES DE PUBLICAR</p>
        <h2>Armá la propuesta a tu ritmo.</h2>
        <ol><li><strong>Contá de qué se trata.</strong><span>El título y la descripción presentan el evento en la cartelera.</span></li><li><strong>Sumá artistas cuando quieras.</strong><span>Podés agregarlos ahora o después de guardar.</span></li><li><strong>Subí una imagen.</strong><span>Después de crear el evento podrás subir una imagen con texto alternativo desde su editor.</span></li><li><strong>Configurá las entradas.</strong><span>El precio base se define para cada función.</span></li></ol>
        <p>Al guardar, el evento queda privado. Luego vas a poder agregar funciones y decidir cuándo publicarlo.</p>
      </aside>
    </div>
  </main>;
}
