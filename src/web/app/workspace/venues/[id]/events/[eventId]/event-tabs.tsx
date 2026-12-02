"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const sections = [
  { label: "Información", segment: "" },
  { label: "Funciones", segment: "/performances" },
  { label: "Cupones e invitaciones", segment: "/coupons" },
  { label: "Artistas", segment: "/artists" },
  { label: "Ventas", segment: "/sales" },
] as const;

export function EventTabs({ base }: { base: string }) {
  const pathname = usePathname();
  return <nav className="event-tabs-shell" aria-label="Secciones del evento"><div className="event-tabs-inner">
    {sections.map(({ label, segment }) => {
      const href = base + segment;
      const current = segment ? pathname === href || pathname.startsWith(`${href}/`) : pathname === base;
      return <Link key={label} href={href} aria-current={current ? "page" : undefined} className={current ? "event-tab event-tab-active" : "event-tab"}>{label}</Link>;
    })}
  </div></nav>;
}
