import Link from "next/link";
import { Card } from "@/components/ui/card";
import { EventForm } from "../event-form";

export default async function NewEvent({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link href={`/workspace/venues/${id}/events`} className="underline">Volver a eventos</Link><Card className="space-y-5 p-6"><h1 className="text-2xl font-semibold">Crear evento</h1><p>El evento se guardará como borrador privado.</p><EventForm venueId={id} /></Card></main>;
}
