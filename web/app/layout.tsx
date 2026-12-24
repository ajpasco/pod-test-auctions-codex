import { GeistSans } from "geist/font/sans";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Navigation } from "../components/navigation";
import "./globals.css";

export const metadata: Metadata = { title: "Lotline" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={GeistSans.className}>
      <body><Navigation />{children}</body>
    </html>
  );
}
