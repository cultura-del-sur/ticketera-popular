export type VenueRole = "superadmin" | "venue_admin" | "artist" | "door";

const ROLE_LABELS: Record<VenueRole, string> = {
  superadmin: "Superadmin",
  venue_admin: "Administración del espacio",
  artist: "Artista",
  door: "Puerta",
};

/** The user's roles at one venue as text, in the order the API sends them; unknown codes are skipped. */
export function roleLabels(roles: readonly string[] | undefined): string[] {
  return (roles ?? []).flatMap((role) => Object.hasOwn(ROLE_LABELS, role) ? [ROLE_LABELS[role as VenueRole]] : []);
}

/** One line naming the roles, e.g. «Administración del espacio · Puerta». */
export function roleText(roles: readonly string[] | undefined): string {
  return roleLabels(roles).join(" · ");
}
