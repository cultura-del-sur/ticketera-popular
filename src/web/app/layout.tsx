import type { ReactNode } from "react";
import Link from "next/link";
import Script from "next/script";
import { ThemeToggle } from "@/components/theme-toggle";
import "./globals.css";

export const metadata = { title: "Ticketera Popular" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="es-AR" data-theme="dark" suppressHydrationWarning><body className="min-h-screen antialiased">
    <Script id="ticketera-theme-init" strategy="beforeInteractive"
      dangerouslySetInnerHTML={{ __html: 'try{const t=localStorage.getItem("ticketera-theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch{}' }} />
    <header className="app-chrome"><div className="app-chrome-inner">
      <div className="app-brand"><span className="app-brand-mark">T<span>✳</span></span><span>TICKETERA<br /><strong>POPULAR</strong></span></div>
      <span className="app-chrome-tagline">Cultura que nos encuentra</span>
      <Link className="app-chrome-link" href="/workspace">Mi espacio</Link>
      <ThemeToggle />
    </div></header>
    {children}
  </body></html>;
}
