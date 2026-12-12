"use client";

import Link from "next/link";
import { useEffect, useRef, useState, useTransition, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { PERIOD_OPTIONS, STATUS_OPTIONS, hasFilters, parseFilters, webQuery, type TableFilters } from "./event-table-model";

const SEARCH_DELAY_MS = 400;

/**
 * Search, status and period, above the results they filter. A plain GET form; with JavaScript the selects apply on
 * change and the search after a pause or Enter. The navigation runs as a transition, so the form keeps its focus and
 * values while the results region stays mounted and reports `aria-busy`.
 */
export function EventFilterArea({ filters, children }: { filters: TableFilters; children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const form = useRef<HTMLFormElement>(null);
  const search = useRef<HTMLInputElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const [q, setQ] = useState(filters.q);
  const [estado, setEstado] = useState(filters.estado);
  const [periodo, setPeriodo] = useState(filters.periodo);
  const [pending, startTransition] = useTransition();

  // Follow the URL (e.g. «Limpiar filtros») unless the person is typing.
  useEffect(() => {
    if (document.activeElement !== search.current) setQ(filters.q);
  }, [filters.q]);
  useEffect(() => { setEstado(filters.estado); setPeriodo(filters.periodo); }, [filters.estado, filters.periodo]);
  useEffect(() => () => clearTimeout(timer.current), []);

  function apply() {
    clearTimeout(timer.current);
    if (!form.current) return;
    const data = new FormData(form.current);
    const next = parseFilters(new URLSearchParams([...data.entries()].map(([key, value]) => [key, String(value)])));
    startTransition(() => router.replace(`${pathname}${webQuery(next)}`, { scroll: false }));
  }

  return <>
  <form ref={form} method="get" action={pathname} role="search" aria-label="Filtrar eventos" className="event-filters"
    onSubmit={(event) => { event.preventDefault(); apply(); }}>
    <div className="event-filters-search">
      <label htmlFor="event-filter-q">Buscar por título</label>
      <input ref={search} id="event-filter-q" name="q" type="search" maxLength={200} placeholder="Ej.: La Gran Obra" value={q}
        onChange={(event) => { setQ(event.target.value); clearTimeout(timer.current); timer.current = setTimeout(apply, SEARCH_DELAY_MS); }} />
    </div>
    <div>
      <label htmlFor="event-filter-estado">Estado</label>
      <select id="event-filter-estado" name="estado" value={estado} onChange={(event) => { setEstado(event.target.value); apply(); }}>
        {STATUS_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </div>
    <div>
      <label htmlFor="event-filter-periodo">Período</label>
      <select id="event-filter-periodo" name="periodo" value={periodo} onChange={(event) => { setPeriodo(event.target.value); apply(); }}>
        {PERIOD_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </div>
    <noscript><button type="submit" className="event-filters-submit">Aplicar filtros</button></noscript>
    {hasFilters(filters) && <div className="event-filters-actions"><Link className="event-filters-clear" href={pathname}>Limpiar filtros</Link></div>}
  </form>
  <div className="event-table-results" aria-busy={pending}>{children}</div>
  </>;
}
