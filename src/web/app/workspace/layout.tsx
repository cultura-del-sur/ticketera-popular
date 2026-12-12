import type { ReactNode } from "react";
import "filepond/dist/filepond.min.css";
import "filepond-plugin-image-preview/dist/filepond-plugin-image-preview.css";
import "filepond-plugin-image-edit/dist/filepond-plugin-image-edit.css";
import localFont from "next/font/local";
import { HudWash } from "./hud-wash";
import "./workspace.css";
import "./workspace-operations.css";
import "./management.css";
import "./hud.css";

// HUD theme fonts, committed in app/fonts (OFL, latin subset) so the build needs no network.
// Archivo's width axis gives the condensed display cut.
const hudSans = localFont({
  src: "../fonts/Archivo-wdth-wght-latin.woff2",
  weight: "100 900",
  declarations: [{ prop: "font-stretch", value: "62% 125%" }],
  variable: "--font-hud-sans",
  display: "swap",
});
const hudMono = localFont({
  src: "../fonts/JetBrainsMono-wght-latin.woff2",
  weight: "100 800",
  variable: "--font-hud-mono",
  display: "swap",
});

// The app chrome lives in the root layout, outside this tree, so the font families are exposed on <body> too.
const hudFontVars = `body:has(#workspace-hud){--font-hud-sans:${hudSans.style.fontFamily};--font-hud-mono:${hudMono.style.fontFamily}}`;

export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  return <div id="workspace-hud" className={`workspace-surface ${hudSans.variable} ${hudMono.variable}`}>
    <style dangerouslySetInnerHTML={{ __html: hudFontVars }} />
    <HudWash />
    {children}
  </div>;
}
