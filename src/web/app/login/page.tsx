import { signIn } from "@/app/actions";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import "./login.css";

export default async function Login({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  return <main className="login-stage">
    <section className="login-intro"><p>UN ESPACIO PARA HACER CULTURA</p><h1>La función<br />empieza <em>acá.</em></h1><div className="login-intro-rule" /><p className="login-intro-copy">Programá, compartí y recibí a tu comunidad desde un mismo lugar.</p><span className="login-intro-art" aria-hidden="true">✳</span></section>
    <Card className="login-card w-full space-y-6 p-6">
      <div><p className="login-eyebrow">INGRESO AL ESPACIO</p><h2>Bienvenido de nuevo.</h2><p className="mt-2 text-sm text-muted-foreground">Usá tu cuenta de Ticketera Popular.</p></div>
      {error && <Alert>{error === "unavailable" ? "No pudimos conectar con el servicio. Reintentá." : "Usuario o contraseña incorrectos."}</Alert>}
      <form action={signIn} className="space-y-4">
        <label className="block space-y-1 text-sm font-medium">Usuario<input name="username" autoComplete="username" required className="w-full rounded-md border border-border px-3 py-2" /></label>
        <label className="block space-y-1 text-sm font-medium">Contraseña<input name="password" type="password" autoComplete="current-password" required className="w-full rounded-md border border-border px-3 py-2" /></label>
        <Button type="submit" className="min-h-11 w-full">Ingresar</Button>
      </form>
    </Card>
  </main>;
}
