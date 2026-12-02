"use client";

import { useState } from "react";
import "./preview.css";

type Screen = "cartelera" | "compra" | "puerta";

const tabs: { id: Screen; label: string; number: string }[] = [
  { id: "cartelera", label: "Cartelera", number: "01" },
  { id: "compra", label: "Compra", number: "02" },
  { id: "puerta", label: "Puerta", number: "03" },
];

function Poster({ small = false }: { small?: boolean }) {
  return <div className={`uxp-poster${small ? " uxp-poster-small" : ""}`} aria-label="Afiche ilustrativo de La Gran Obra" role="img">
    <span className="uxp-poster-top">EL TALLER PRESENTA</span>
    <span className="uxp-poster-orbit uxp-poster-orbit-one" />
    <span className="uxp-poster-orbit uxp-poster-orbit-two" />
    <span className="uxp-poster-sun" />
    <span className="uxp-poster-title">LA<br />GRAN<br /><em>OBRA</em></span>
    <span className="uxp-poster-bottom">TEATRO VIVO · BUENOS AIRES</span>
  </div>;
}

function Cartelera({ onChoose }: { onChoose: () => void }) {
  return <div className="uxp-screen uxp-catalog">
    <section className="uxp-hero">
      <div className="uxp-hero-copy">
        <p className="uxp-eyebrow"><span className="uxp-eyebrow-line" /> CULTURA QUE NOS ENCUENTRA</p>
        <h1>Una entrada.<br /><em>Mucho por vivir.</em></h1>
        <p className="uxp-hero-description">Obras, música y encuentros cerca tuyo. Elegí una función y sé parte de los espacios que hacen cultura todos los días.</p>
        <div className="uxp-hero-actions"><button className="uxp-button uxp-button-dark" onClick={onChoose}>Explorar funciones <span aria-hidden="true">↗</span></button><span>BUENOS AIRES · 2026</span></div>
      </div>
      <div className="uxp-hero-art"><div className="uxp-hero-stamp">HECHO<br />EN<br />COMUNIDAD <span>✳</span></div><Poster /></div>
    </section>

    <section className="uxp-listing">
      <div className="uxp-section-head"><div><p className="uxp-overline">PRÓXIMAMENTE EN EL TALLER</p><h2>La agenda está viva<span>.</span></h2></div><span className="uxp-count">01 EVENTO PUBLICADO</span></div>
      <div className="uxp-event-row">
        <div className="uxp-date"><strong>04</strong><span>DIC<br />VIE</span></div>
        <div className="uxp-event-copy"><div className="uxp-event-labels"><span className="uxp-tag">TEATRO · 20:00 H</span><span className="uxp-availability"><span /> Entradas disponibles</span></div><h3>La Gran Obra</h3><p>Una noche para encontrarnos alrededor de una historia que nos pertenece.</p><div className="uxp-event-meta"><span>✳ Espacio El Taller</span><span>◷ 90 min</span></div></div>
        <div className="uxp-event-action"><span>DESDE</span><strong>ARS 5.000</strong><button className="uxp-button uxp-button-outline" onClick={onChoose}>Ver entradas <span aria-hidden="true">↗</span></button></div>
      </div>
    </section>
  </div>;
}

function Compra({ onBack }: { onBack: () => void }) {
  const [quantity, setQuantity] = useState(2);
  const [invitation, setInvitation] = useState(false);
  const unit = 5000;
  const total = invitation ? 0 : quantity * unit;
  const money = (amount: number) => `ARS ${new Intl.NumberFormat("es-AR").format(amount)}`;

  return <div className="uxp-screen uxp-checkout">
    <div className="uxp-checkout-heading"><button className="uxp-text-button" onClick={onBack}>← Volver a la cartelera</button><span className="uxp-checkout-step">PASO 01 / 02 · REVISÁ TU COMPRA</span></div>
    <div className="uxp-checkout-grid">
      <div className="uxp-checkout-main"><p className="uxp-overline">TU PRÓXIMO PLAN</p><h1>Nos vemos<br /><em>en la función.</em></h1><p className="uxp-checkout-lead">Elegí cuántas entradas necesitás. Antes de confirmar, vas a ver siempre el precio completo.</p>
        <div className="uxp-selected-event"><Poster small /><div><span className="uxp-tag">TEATRO · EL TALLER</span><h2>La Gran Obra</h2><p>Viernes 4 de diciembre · 20:00 h</p><p>Buenos Aires, Argentina</p></div></div>
        <div className="uxp-quantity-row"><div><strong>Entradas generales</strong><p>Una entrada por persona</p></div><div className="uxp-stepper"><button aria-label="Quitar una entrada" disabled={quantity <= 1} onClick={() => setQuantity(quantity - 1)}>−</button><span aria-live="polite">{quantity}</span><button aria-label="Agregar una entrada" disabled={quantity >= 4} onClick={() => setQuantity(quantity + 1)}>+</button></div></div>
        <div className="uxp-buyer-fields"><p className="uxp-overline">DATOS DE QUIEN COMPRA</p><div><label>Nombre y apellido<input type="text" placeholder="Tu nombre completo" /></label><label>Correo electrónico<input type="email" placeholder="nombre@correo.com" /></label></div><small>Campos ilustrativos: esta vista no guarda datos personales.</small></div>
        <button className="uxp-coupon" onClick={() => setInvitation(!invitation)}><span>{invitation ? "✓" : "+"}</span>{invitation ? "Invitación de prueba aplicada" : "Probar una invitación de cortesía"}<span aria-hidden="true">↗</span></button>
      </div>
      <aside className="uxp-order-card"><p className="uxp-overline">RESUMEN DE COMPRA</p><h2>Todo claro,<br /><em>desde el inicio.</em></h2><div className="uxp-price-lines"><div><span>Entradas · {quantity} × {money(unit)}</span><strong>{money(quantity * unit)}</strong></div><div><span>Descuento</span><strong>{invitation ? `− ${money(quantity * unit)}` : money(0)}</strong></div><div><span>Costo de servicio</span><strong>{money(0)}</strong></div></div><div className="uxp-price-total"><span>Total</span><strong>{money(total)}</strong></div><button className="uxp-button uxp-button-coral" type="button" onClick={() => window.alert("Esta es una vista de diseño: no se crea una compra real.")}>{invitation ? "Confirmar invitación" : "Continuar al pago"}<span aria-hidden="true">↗</span></button><p className="uxp-order-note">{invitation ? "Las invitaciones se emiten sin pasar por Mercado Pago." : "El pago se confirma cuando el proveedor lo aprueba. Esta vista no cobra ni reserva entradas."}</p><div className="uxp-order-footer">🔒 &nbsp; Tus datos y tu compra, protegidos.</div></aside>
    </div>
  </div>;
}

type DoorState = "ready" | "admitted" | "duplicate" | "pending" | "invalid" | "offline";
const doorStates: { id: DoorState; label: string; title: string; detail: string; code?: string }[] = [
  { id: "ready", label: "Listo", title: "Esperando entrada", detail: "La siguiente lectura necesita confirmación del servidor." },
  { id: "admitted", label: "Admitido", title: "¡Adelante!", detail: "Registrada a las 20:14 para esta función.", code: "ABCD2345" },
  { id: "duplicate", label: "Duplicado", title: "Ya registrada", detail: "Primer ingreso a las 20:14. Verificá antes de dejar pasar.", code: "ABCD2345" },
  { id: "pending", label: "Pendiente", title: "Pago pendiente", detail: "Todavía no hay una entrada válida. Consultá a la administración.", code: "EFGH6789" },
  { id: "invalid", label: "Inválido", title: "Entrada no válida", detail: "Revisá el código y la función. No se registró un ingreso." },
  { id: "offline", label: "Sin conexión", title: "Sin confirmar", detail: "No podemos confirmar el ingreso. Reintentá la consulta." },
];

function Puerta() {
  const [result, setResult] = useState<DoorState>("admitted");
  const current = doorStates.find((item) => item.id === result)!;
  return <div className="uxp-screen uxp-door">
    <div className="uxp-door-intro"><div><p className="uxp-overline">HERRAMIENTAS PARA EL EQUIPO</p><h1>Una puerta ágil.<br /><em>Un ingreso claro.</em></h1><p>La respuesta queda visible hasta que la persona de puerta decide escanear otra entrada. Sin conexión, no se muestra un ingreso confirmado.</p><div className="uxp-door-key"><span className="uxp-key-dot" /> Estados simulados · No registra ingresos</div><div className="uxp-state-picker" aria-label="Elegir estado de ejemplo">{doorStates.filter((item) => item.id !== "ready").map((item) => <button key={item.id} className={result === item.id ? "uxp-state-selected" : ""} aria-pressed={result === item.id} onClick={() => setResult(item.id)}>{item.label}</button>)}</div></div><div className="uxp-door-decoration" aria-hidden="true">✳</div></div>
    <div className="uxp-phone"><div className="uxp-phone-top"><span>9:41</span><span>●●● ▰</span></div><div className="uxp-phone-header"><span className="uxp-phone-back">← Funciones asignadas</span><div><span className="uxp-tag">EL TALLER · PUERTA</span><h2>La Gran Obra</h2><p>Viernes 4 de diciembre · 20:00 h</p></div></div><div className="uxp-camera"><div className="uxp-scan-corner uxp-corner-a" /><div className="uxp-scan-corner uxp-corner-b" /><div className="uxp-scan-corner uxp-corner-c" /><div className="uxp-scan-corner uxp-corner-d" /><div className="uxp-qr-pattern" aria-hidden="true">▣ ▪ ▣<br />▪ ▣ ▪<br />▣ ▪ ▣</div><span>Ubicá el QR dentro del marco</span></div><div className={`uxp-result uxp-result-${result}`} role="status" aria-live="polite"><div className="uxp-result-icon">{result === "admitted" ? "✓" : result === "duplicate" ? "↺" : result === "pending" ? "◷" : result === "invalid" ? "!" : "⌁"}</div><div><span className="uxp-result-label">{current.label.toUpperCase()}</span><h3>{current.title}</h3>{current.code && <strong className="uxp-result-code">Entrada {current.code}</strong>}<p>{current.detail}</p></div></div><button className="uxp-button uxp-button-dark uxp-phone-button" onClick={() => setResult(result === "ready" ? "admitted" : "ready")}>{result === "ready" ? "Simular lectura válida" : "Escanear otra entrada"}<span aria-hidden="true">↗</span></button><div className="uxp-phone-home" /></div>
  </div>;
}

export default function PreviewPage() {
  const [screen, setScreen] = useState<Screen>("cartelera");
  const [theme, setTheme] = useState<"light" | "dark">("dark");
  return <main className="uxp" data-theme={theme}><div className="uxp-notice"><span>VISTA PREVIA DE DISEÑO</span><span>Concepto ilustrativo · sin operaciones reales</span></div><header className="uxp-header"><div className="uxp-logo"><span className="uxp-logo-mark">T<span>✳</span></span><span>TICKETERA<br /><strong>POPULAR</strong></span></div><nav aria-label="Pantallas de la vista previa" className="uxp-nav">{tabs.map((tab) => <button key={tab.id} className={screen === tab.id ? "uxp-nav-active" : ""} aria-current={screen === tab.id ? "page" : undefined} onClick={() => setScreen(tab.id)}><small>{tab.number}</small>{tab.label}</button>)}</nav><div className="uxp-header-tools"><span className="uxp-header-side">EL TALLER / PILOTO</span><button className="uxp-theme-toggle" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label={`Activar tema ${theme === "dark" ? "claro" : "oscuro"}`} aria-pressed={theme === "dark"}><span key={theme} aria-hidden="true">{theme === "dark" ? "☀" : "◐"}</span></button></div></header>
    {screen === "cartelera" ? <Cartelera onChoose={() => setScreen("compra")} /> : screen === "compra" ? <Compra onBack={() => setScreen("cartelera")} /> : <Puerta />}
    <footer className="uxp-footer"><span>✳ TICKETERA POPULAR</span><span>Una dirección visual para conversar, no una identidad de marca aprobada.</span><a href="/">Volver a la app actual ↗</a></footer>
  </main>;
}
