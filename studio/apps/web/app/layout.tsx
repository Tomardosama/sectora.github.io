import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sectora Studio | Marketing inmobiliario",
  description: "Planifica, revisa y mejora campañas inmobiliarias con control humano.",
  applicationName: "Sectora Studio",
  themeColor: "#142d24",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="es"><body>{children}</body></html>;
}
