"use client";

import { useState } from "react";
import Link from "next/link";

export type CalendarPerformance = {
  id: string;
  starts_at_local: string;
  publication_state: string;
  availability_state: string;
};

const publicationLabels: Record<string, string> = {
  draft: "Borrador privado", scheduled: "Publicación programada", public: "Pública", hidden: "Oculta",
};
const saleLabels: Record<string, string> = {
  not_configured: "Venta sin configurar", not_yet_open: "Venta aún no abierta",
  available: "Entradas disponibles", paused: "Venta pausada", exhausted: "Entradas agotadas", closed: "Venta cerrada",
};
const weekdays = ["L", "M", "X", "J", "V", "S", "D"];
const weekdayNames = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"];

function monthLabel(year: number, month: number) {
  const value = new Intl.DateTimeFormat("es-AR", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(year, month, 1)));
  return value.charAt(0).toUpperCase() + value.slice(1);
}

export function EventCalendar({ performances, today, manageHref }: { performances: CalendarPerformance[]; today: string; manageHref: string }) {
  const ordered = [...performances].sort((a, b) => a.starts_at_local.localeCompare(b.starts_at_local));
  const first = ordered.find((item) => item.starts_at_local.slice(0, 10) >= today) ?? ordered[0];
  const [month, setMonth] = useState((first?.starts_at_local ?? today).slice(0, 7));
  const [selectedDate, setSelectedDate] = useState<string | null>(first?.starts_at_local.slice(0, 10) ?? null);
  const [yearNumber, monthNumber] = month.split("-").map(Number);
  const monthIndex = monthNumber - 1;
  const firstWeekday = (new Date(Date.UTC(yearNumber, monthIndex, 1)).getUTCDay() + 6) % 7;
  const daysInMonth = new Date(Date.UTC(yearNumber, monthIndex + 1, 0)).getUTCDate();
  const dates = new Map<string, CalendarPerformance[]>();
  for (const item of ordered) {
    const date = item.starts_at_local.slice(0, 10);
    dates.set(date, [...(dates.get(date) ?? []), item]);
  }
  const visible = ordered.filter((item) => item.starts_at_local.startsWith(month));
  const selected = selectedDate?.startsWith(month) ? dates.get(selectedDate) ?? [] : [];
  const selectedDateText = selectedDate ? new Intl.DateTimeFormat("es-AR", { dateStyle: "full", timeZone: "UTC" }).format(new Date(`${selectedDate}T12:00:00Z`)) : "";

  function moveMonth(offset: number) {
    const target = new Date(Date.UTC(yearNumber, monthIndex + offset, 1));
    const next = `${target.getUTCFullYear()}-${String(target.getUTCMonth() + 1).padStart(2, "0")}`;
    setMonth(next);
    setSelectedDate(null);
  }

  return <section className="event-calendar" aria-label="Calendario de funciones">
    <div className="event-calendar-heading"><div><p className="workspace-eyebrow">CALENDARIO</p><h2>Funciones</h2></div><span>{performances.length} programada{performances.length === 1 ? "" : "s"}</span></div>
    <div className="event-calendar-month"><h3 aria-live="polite">{monthLabel(yearNumber, monthIndex)}</h3><div><button type="button" onClick={() => moveMonth(-1)} aria-label="Mes anterior">←</button><button type="button" onClick={() => moveMonth(1)} aria-label="Mes siguiente">→</button></div></div>
    <div className="event-calendar-grid">
      {weekdays.map((day, index) => <abbr key={index} title={weekdayNames[index]} className="event-calendar-weekday">{day}</abbr>)}
      {Array.from({ length: firstWeekday }, (_, index) => <span key={`blank-${index}`} aria-hidden="true" />)}
      {Array.from({ length: daysInMonth }, (_, index) => {
        const day = index + 1;
        const date = `${month}-${String(day).padStart(2, "0")}`;
        const count = dates.get(date)?.length ?? 0;
        return count ? <button key={date} type="button" className={selectedDate === date ? "event-calendar-day event-calendar-day-selected" : "event-calendar-day event-calendar-day-marked"} onClick={() => setSelectedDate(date)} aria-label={`${day} de ${monthLabel(yearNumber, monthIndex)}: ${count} función${count === 1 ? "" : "es"}`} aria-pressed={selectedDate === date}>{day}<span aria-hidden="true" /></button> : <span key={date} className={date === today ? "event-calendar-day event-calendar-today" : "event-calendar-day"}>{day}</span>;
      })}
    </div>
    {selected.length > 0 ? <div className="event-calendar-selection" aria-live="polite"><ul>{selected.map((item, index) => <li key={item.id} className="event-calendar-function-card"><p className="event-calendar-card-eyebrow">FUNCIÓN{selected.length > 1 ? ` ${String(index + 1).padStart(2, "0")}` : ""}</p><h3>{selectedDateText.charAt(0).toUpperCase() + selectedDateText.slice(1)}</h3><p className="event-calendar-card-time">{item.starts_at_local.slice(11, 16)} h <span>Horario local del espacio</span></p><div className="event-calendar-card-status"><span>{publicationLabels[item.publication_state] ?? "Estado sin confirmar"}</span><span>{saleLabels[item.availability_state] ?? "Venta sin confirmar"}</span></div><Link className="event-calendar-card-link" href={`${manageHref}/${item.id}`} aria-label={`Abrir detalle de la función del ${selectedDate} a las ${item.starts_at_local.slice(11, 16)}`}>Abrir detalle de la función <span aria-hidden="true">↗</span></Link></li>)}</ul></div> : <p className="event-calendar-empty">{visible.length ? "Elegí una fecha marcada para ver sus funciones." : "No hay funciones programadas este mes."}</p>}
    <Link className="event-calendar-manage" href={manageHref}>Administrar funciones ↗</Link>
  </section>;
}
