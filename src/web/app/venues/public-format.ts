import type { PublicPerformance } from "@/lib/public-offers";

export function performanceDate(performance: PublicPerformance) {
  const date = new Date(performance.starts_at);
  const zone = performance.venue_timezone;
  return {
    day: new Intl.DateTimeFormat("es-AR", { day: "2-digit", timeZone: zone }).format(date),
    month: new Intl.DateTimeFormat("es-AR", { month: "short", timeZone: zone }).format(date).replace(".", ""),
    weekday: new Intl.DateTimeFormat("es-AR", { weekday: "long", timeZone: zone }).format(date),
    time: performance.starts_at_local.slice(11, 16),
  };
}
