import "../styles/globals.css";
import type { Metadata } from "next";
import type { ReactNode } from "react";

import { AppShell } from "../components/AppShell";

export const metadata: Metadata = {
  title: "Fashion Demand Forecasting",
  description: "Competition-ready dashboard for fashion demand forecasting and business analytics."
};

type RootLayoutProps = {
  children: ReactNode;
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="en">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
