const wallFormatter = (timeZone: string) => new Intl.DateTimeFormat("en-CA", {
  timeZone, year: "numeric", month: "2-digit", day: "2-digit",
  hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});

function wallParts(date: Date, formatter: Intl.DateTimeFormat) {
  const parts = Object.fromEntries(formatter.formatToParts(date).map(({ type, value }) => [type, value]));
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
}

export function venueNow(timeZone: string) {
  return wallParts(new Date(), wallFormatter(timeZone));
}

export function venueWallTimeToIso(value: string, timeZone: string): string | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(value);
  if (!match) return null;
  const [, year, month, day, hour, minute] = match.map(Number);
  const wallUtc = Date.UTC(year, month - 1, day, hour, minute);
  if (new Date(wallUtc).toISOString().slice(0, 16) !== value) return null;
  const formatter = wallFormatter(timeZone);
  const offsets = new Set<number>();
  for (let hours = -36; hours <= 36; hours += 6) {
    const sample = wallUtc + hours * 3_600_000;
    const parts = wallParts(new Date(sample), formatter);
    offsets.add(Date.parse(`${parts}:00Z`) - sample);
  }
  const matches = [...offsets].map((offset) => wallUtc - offset)
    .filter((instant) => wallParts(new Date(instant), formatter) === value);
  // Invalid or repeated local times need an explicit offset; do not guess.
  return matches.length === 1 ? new Date(matches[0]).toISOString() : null;
}
