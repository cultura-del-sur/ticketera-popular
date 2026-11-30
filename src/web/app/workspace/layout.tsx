import type { ReactNode } from "react";
import { Archivo, JetBrains_Mono } from "next/font/google";
import "./workspace.css";
import "./workspace-operations.css";
import "./management.css";
import "./hud.css";

// HUD theme fonts, self-hosted by next/font. Archivo's width axis gives the condensed display cut.
const hudSans = Archivo({ subsets: ["latin"], axes: ["wdth"], variable: "--font-hud-sans", display: "swap" });
const hudMono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-hud-mono", display: "swap" });

// The app chrome lives in the root layout, outside this tree, so the font families are exposed on <body> too.
const hudFontVars = `body:has(#workspace-hud){--font-hud-sans:${hudSans.style.fontFamily};--font-hud-mono:${hudMono.style.fontFamily}}`;

export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  return <div id="workspace-hud" className={`workspace-surface ${hudSans.variable} ${hudMono.variable}`}>
    <style dangerouslySetInnerHTML={{ __html: hudFontVars }} />
    {/* Decorative wash lights (hud.css, .hud-wash); hidden from assistive tech. */}
    <div className="hud-wash" aria-hidden="true"><span /><span /><span /><span /></div>
    {children}
  </div>;
}
