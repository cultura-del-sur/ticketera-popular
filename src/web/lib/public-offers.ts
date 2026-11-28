export type PublicPerformance = {
  id: string;
  starts_at: string;
  starts_at_local: string;
  venue_timezone: string;
  availability: {
    state: "not_configured" | "not_yet_open" | "available" | "paused" | "exhausted" | "closed";
    price_minor: number | null;
    available_quantity: number;
    next_opens_at: string | null;
  };
};

export type PublicEvent = {
  id: string;
  venue_id: string;
  venue_slug: string;
  title: string;
  description: string;
  artists: { name: string }[];
  images: { url: string; alt: string }[];
  performances: PublicPerformance[];
};

export function offerLabel(state: PublicPerformance["availability"]["state"]): string {
  return {
    not_configured: "Venta no configurada",
    not_yet_open: "Venta aún no abierta",
    available: "Entradas disponibles",
    paused: "Venta pausada hasta la próxima etapa",
    exhausted: "Entradas agotadas",
    closed: "Venta cerrada",
  }[state];
}

export function money(minor: number): string {
  return new Intl.NumberFormat("es-AR", { style: "currency", currency: "ARS" }).format(minor / 100);
}
