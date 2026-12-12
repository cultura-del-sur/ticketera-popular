export type PublicPerformance = {
  id: string;
  starts_at: string;
  starts_at_local: string;
  venue_timezone: string;
  /** Not started yet, with the same rule as next_performance_id; computed by the API. */
  upcoming: boolean;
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
  /** Earliest public performance that has not started yet; null when all have passed. The admin preview omits it. */
  next_performance_id?: string | null;
  /** Public performances that have not started yet, with the same rule as next_performance_id. */
  upcoming_performance_count?: number;
};

/** The performance the venue grid presents as «Próxima», chosen by the backend. */
export function nextPerformance(event: Pick<PublicEvent, "performances" | "next_performance_id">): PublicPerformance | undefined {
  if (!event.next_performance_id) return undefined;
  return event.performances.find((performance) => performance.id === event.next_performance_id);
}

export function offerLabel(state: PublicPerformance["availability"]["state"]): string {
  return {
    not_yet_open: "Aún no está a la venta",
    available: "Entradas disponibles",
    exhausted: "Entradas agotadas",
    closed: "Venta cerrada",
  }[state];
}
