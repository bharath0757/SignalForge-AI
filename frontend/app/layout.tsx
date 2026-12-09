import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "SignalForge AI | Evidence-first research",
  description:
    "An evidence-first Indian equity research desk and paper portfolio laboratory. Synthetic offline demo; no investment advice.",
};
export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
