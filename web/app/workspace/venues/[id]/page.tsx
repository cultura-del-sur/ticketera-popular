import Link from "next/link";
import { redirect } from "next/navigation";
import { Alert } from "@/components/ui/alert";
import { Card } from "@/components/ui/card";
import { apiGet, type Venue } from "@/lib/api";

export default async function VenuePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const response = await apiGet(`/venues/${encodeURIComponent(id)}/`);
  if (!response) redirect("/login");
  if (response.status === 403) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>Este espacio ya no está activo para tu sesión o cambió tu acceso.</Alert><Link className="underline" href="/workspace">Volver a mis espacios</Link></main>;
  if (!response.ok) return <main className="mx-auto max-w-3xl space-y-4 p-6"><Alert>No pudimos cargar el espacio. Reintentá o elegí otro espacio.</Alert><Link className="underline" href={`/workspace/venues/${encodeURIComponent(id)}`}>Reintentar</Link><Link className="block underline" href="/workspace">Volver a mis espacios</Link></main>;
  const venue = await response.json() as Venue;
  return <main className="mx-auto max-w-3xl space-y-6 p-6"><Link className="underline" href="/workspace">Mis espacios</Link><Card className="space-y-3 p-6"><h1 className="text-2xl font-semibold">{venue.name}</h1><p className="text-muted-foreground">Espacio activo de administración</p><Link className="block font-medium underline" href={`/workspace/venues/${venue.id}/events`}>Administrar eventos</Link><Link className="block font-medium underline" href={`/workspace/venues/${venue.id}/payment`}>Estado de la cuenta de cobros</Link><Link className="block font-medium underline" href={`/workspace/venues/${venue.id}/deliveries`}>Buscar entregas de entradas</Link></Card></main>;
}
