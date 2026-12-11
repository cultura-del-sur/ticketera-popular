import Link from "next/link";
import "./event-table.css";
import { nextText, soldLabel, soldRatio, soldText, statusDate, statusLabel, type EventRow } from "./event-table-model";

function Status({ row, timeZone }: { row: EventRow; timeZone: string }) {
  const date = statusDate(row, timeZone);
  return <span className="event-table-status">
    <span className="publication-status-badge" data-state={row.publication_status.state}>{statusLabel(row.publication_status.state)}</span>
    {date && <span className="event-table-muted"> · {date}</span>}
  </span>;
}

function Title({ row, href }: { row: EventRow; href: string }) {
  return <>
    <Link className="event-table-title" href={href}>{row.title}</Link>
    {!row.is_active && <span className="event-table-sub">Desactivado</span>}
  </>;
}

function SoldBar({ row }: { row: EventRow }) {
  return <span className="event-table-bar" aria-hidden="true"><i style={{ width: `${Math.round(soldRatio(row) * 100)}%` }} /></span>;
}

/** The venue's events: a table from 640 px, a list of labeled summaries below it. Only one is exposed at a time. */
export function EventTable({ rows, venueId, venueName, timeZone }: { rows: EventRow[]; venueId: string; venueName: string; timeZone: string }) {
  const href = (row: EventRow) => `/workspace/venues/${encodeURIComponent(venueId)}/events/${encodeURIComponent(row.id)}`;
  const caption = venueName ? `Eventos de ${venueName}` : "Eventos del espacio";
  return <>
    <div className="event-table-frame">
      <table className="event-table">
        <caption className="sr-only">{caption}</caption>
        <thead><tr>
          <th scope="col">Evento</th>
          <th scope="col">Próxima función</th>
          <th scope="col" className="event-table-num">Funciones</th>
          <th scope="col">Estado</th>
          <th scope="col" className="event-table-num">Vendidas</th>
        </tr></thead>
        <tbody>{rows.map((row) => <tr key={row.id}>
          <td><Title row={row} href={href(row)} /></td>
          <td className="event-table-next">{nextText(row, timeZone)}</td>
          <td className="event-table-num">{row.performance_count}</td>
          <td><Status row={row} timeZone={timeZone} /></td>
          <td className="event-table-num" aria-label={soldLabel(row)}>{soldText(row)}<SoldBar row={row} /></td>
        </tr>)}</tbody>
      </table>
    </div>
    <ul className="event-cards" aria-label={caption}>
      {rows.map((row) => <li key={row.id}>
        <h2><Title row={row} href={href(row)} /></h2>
        <dl>
          <dt>Próxima función</dt><dd>{nextText(row, timeZone)}</dd>
          <dt>Funciones</dt><dd>{row.performance_count}</dd>
          <dt>Estado</dt><dd><Status row={row} timeZone={timeZone} /></dd>
          <dt>Vendidas</dt><dd aria-label={soldLabel(row)}>{soldText(row)}<SoldBar row={row} /></dd>
        </dl>
      </li>)}
    </ul>
  </>;
}
