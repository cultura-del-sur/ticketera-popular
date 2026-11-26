"use client";

import { useState } from "react";

export function EventImage({ url, alt }: { url: string; alt: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) return <p className="rounded-md border bg-muted p-4 text-sm">La imagen no está disponible. La información del evento sigue abajo.</p>;
  return <img src={url} alt={alt} onError={() => setFailed(true)} className="max-h-80 w-full rounded-md object-contain" />;
}
