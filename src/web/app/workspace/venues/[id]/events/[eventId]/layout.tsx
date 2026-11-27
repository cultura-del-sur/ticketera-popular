import type { ReactNode } from "react";
import { EventTabs } from "./event-tabs";
import "./event-tabs.css";
import "./event-calendar.css";

export default async function EventLayout({ children, params }: { children: ReactNode; params: Promise<{ id: string; eventId: string }> }) {
  const { id, eventId } = await params;
  const base = `/workspace/venues/${encodeURIComponent(id)}/events/${encodeURIComponent(eventId)}`;
  return <><EventTabs base={base} />{children}</>;
}
