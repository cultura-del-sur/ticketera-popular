"use client";

export function PrintButton() {
  return <button type="button" onClick={() => window.print()} className="rounded-md bg-primary px-4 py-3 text-primary-foreground print:hidden">Imprimir esta lista</button>;
}
