"use client";

import { useEffect, useState } from "react";

type Theme = "dark" | "light";
const storageKey = "ticketera-theme";

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>("dark");

  useEffect(() => {
    const current = document.documentElement.dataset.theme === "light" ? "light" : "dark";
    setTheme(current);
  }, []);

  function toggle() {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem(storageKey, next);
    setTheme(next);
  }

  return <button type="button" className="app-theme-toggle" onClick={toggle}
    aria-label={`Activar tema ${theme === "dark" ? "claro" : "oscuro"}`}
    aria-pressed={theme === "dark"}>
    <span key={theme} aria-hidden="true">{theme === "dark" ? "☀" : "◐"}</span>
  </button>;
}
