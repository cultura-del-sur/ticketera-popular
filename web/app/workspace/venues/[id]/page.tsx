import Link from "next/link";
import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet, type Venue } from "@/lib/api";

export default async function VenuePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/`);
  if (!response) redirect("/login");
  if (response.status === 403) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>Ya no tenés acceso a este espacio, o el enlace no corresponde a uno de tus espacios.</Alert><Link className="underline" href="/workspace">Volver a mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No pudimos cargar el espacio. Actualizá la página para reintentar.</Alert><Link className="underline" href="/workspace">Volver a mis espacios</Link></main>;
  const venue = await response.json() as Venue;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href="/workspace">Mis espacios</Link><Card className="p-6"><h1 className="text-2xl font-semibold">{venue.name}</h1><p className="mt-2 text-muted-foreground">Espacio de administración</p><p className="mt-4 text-sm">Las funciones de eventos y ventas estarán disponibles en próximas historias.</p></Card></main>;
}
