import type { ReactNode } from "react";
import "./globals.css";

export const metadata = { title: "Ticketera Popular" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="es-AR"><body className="min-h-screen antialiased">{children}</body></html>;
}
