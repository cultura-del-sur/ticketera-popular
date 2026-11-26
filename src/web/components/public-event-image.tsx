"use client";

import { useState } from "react";

export function PublicEventImage({ url, alt }: { url: string; alt: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) return <div className="flex min-h-40 items-center justify-center rounded-md border bg-muted p-4 text-center text-sm">Imagen no disponible. La información del evento está en texto.</div>;
  return <img src={url} alt={alt} onError={() => setFailed(true)} className="max-h-72 w-full rounded-md bg-muted object-contain" />;
}
