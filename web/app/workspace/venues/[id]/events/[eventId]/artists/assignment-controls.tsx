"use client";

import { useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { grantArtist, revokeArtist } from "./actions";

export function GrantArtistForm({ venueId, eventId }: { venueId: string; eventId: string }) {
  const [username, setUsername] = useState("");
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();
  return <form onSubmit={(event) => {
    event.preventDefault();
    startTransition(async () => {
      const result = await grantArtist(venueId, eventId, username);
      setMessage(result.ok ? "Acceso asignado." : result.message);
      if (result.ok) setUsername("");
    });
  }} className="space-y-3">
    <label htmlFor="artist-username" className="block font-medium">Usuario de la cuenta artista</label>
    <input id="artist-username" name="username" required value={username} onChange={(event) => setUsername(event.target.value)} className="min-h-11 w-full rounded-md border px-3" autoComplete="off" />
    <p className="text-sm text-muted-foreground">La cuenta debe existir y estar activa. El acceso se limita a este evento.</p>
    <Button type="submit" disabled={pending}>Asignar acceso</Button>
    {message && <p role="status">{message}</p>}
  </form>;
}

export function RevokeArtistButton({ venueId, eventId, assignmentId }: { venueId: string; eventId: string; assignmentId: string }) {
  const [message, setMessage] = useState("");
  const [pending, startTransition] = useTransition();
  return <div className="space-y-2"><Button type="button" disabled={pending} onClick={() => startTransition(async () => {
    const result = await revokeArtist(venueId, eventId, assignmentId);
    setMessage(result.ok ? "Acceso revocado." : result.message);
  })}>Revocar acceso</Button>{message && <p role="status">{message}</p>}</div>;
}
