export type PublicPerformance = {
  id: string;
  starts_at: string;
  starts_at_local: string;
  venue_timezone: string;
  availability: {
    state: "not_yet_open" | "available" | "exhausted" | "closed";
    price: string | null;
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
  service_charge: string;
  artists: { name: string }[];
  image: { url: string; alt: string } | null;
  performances: PublicPerformance[];
};

export function offerLabel(state: PublicPerformance["availability"]["state"]): string {
  return {
    not_yet_open: "Aún no está a la venta",
    available: "Entradas disponibles",
    exhausted: "Entradas agotadas",
    closed: "Venta cerrada",
  }[state];
}
