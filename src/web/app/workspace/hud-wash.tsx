"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

const storageKey = "ticketera-wash";

/**
 * Decorative wash lights behind the workspace (styled in hud.css) and the control that pauses them
 * (WCAG 2.2.2). The button is placed in the root layout's chrome, next to the theme toggle, only while
 * a workspace page is mounted. Under prefers-reduced-motion the lights are already static, so no
 * control is shown.
 */
export function HudWash() {
  const [paused, setPaused] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [slot, setSlot] = useState<HTMLElement | null>(null);

  useEffect(() => {
    try { setPaused(localStorage.getItem(storageKey) === "paused"); } catch { /* storage unavailable: keep playing */ }

    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onMotion = () => setReducedMotion(motion.matches);
    onMotion();
    motion.addEventListener("change", onMotion);

    const chrome = document.querySelector(".app-chrome-inner");
    let host: HTMLSpanElement | null = null;
    if (chrome) {
      host = document.createElement("span");
      host.className = "hud-wash-toggle-slot";
      chrome.insertBefore(host, chrome.querySelector(".app-theme-toggle"));
      setSlot(host);
    }
    return () => {
      motion.removeEventListener("change", onMotion);
      host?.remove();
    };
  }, []);

  function toggle() {
    const next = !paused;
    setPaused(next);
    try { localStorage.setItem(storageKey, next ? "paused" : "playing"); } catch { /* the choice lasts for this page only */ }
  }

  const button = <button type="button" className="hud-wash-toggle" onClick={toggle}
    aria-label="Pausar luces de ambiente" aria-pressed={paused} title={paused ? "Reanudar luces" : "Pausar luces"}>
    <span aria-hidden="true" />
  </button>;

  return <>
    <div className="hud-wash" data-wash={paused ? "paused" : "playing"} aria-hidden="true"><span /><span /><span /><span /></div>
    {slot && !reducedMotion && createPortal(button, slot)}
  </>;
}
