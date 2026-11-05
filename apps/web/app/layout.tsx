import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agent Factory",
  description: "Construí agentes de IA especializados para tu empresa.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
