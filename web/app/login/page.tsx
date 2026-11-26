import { signIn } from "@/app/actions";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export default async function Login({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  return <main className="mx-auto flex min-h-screen max-w-md items-center px-4">
    <Card className="w-full space-y-6 p-6">
      <div><h1 className="text-2xl font-semibold">Ingresar al espacio</h1><p className="mt-2 text-sm text-muted-foreground">Usá tu cuenta de Ticketera Popular.</p></div>
      {error && <Alert>{error === "unavailable" ? "No pudimos conectar con el servicio. Reintentá." : "Usuario o contraseña incorrectos."}</Alert>}
      <form action={signIn} className="space-y-4">
        <label className="block space-y-1 text-sm font-medium">Usuario<input name="username" autoComplete="username" required className="w-full rounded-md border border-border px-3 py-2" /></label>
        <label className="block space-y-1 text-sm font-medium">Contraseña<input name="password" type="password" autoComplete="current-password" required className="w-full rounded-md border border-border px-3 py-2" /></label>
        <Button type="submit" className="min-h-11 w-full">Ingresar</Button>
      </form>
    </Card>
  </main>;
}
