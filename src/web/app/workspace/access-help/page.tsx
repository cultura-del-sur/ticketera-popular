import Link from "next/link";
import { Card } from "@/components/ui/card";

export default function AccessHelp() {
  return <main className="workspace-ops-page mx-auto space-y-4"><Link className="underline" href="/workspace">Volver a mis espacios</Link><Card className="space-y-3 p-6"><h1 className="text-2xl font-semibold">Solicitar acceso</h1><p>Pedile a una persona administradora de Ticketera Popular que te asigne al espacio que necesitás administrar.</p><p>Después de recibir el acceso, volvé a Mis espacios y actualizá la página.</p></Card></main>;
}
