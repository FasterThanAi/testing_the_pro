import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Rusborn Training Platform",
  description: "AI corporate training platform for manufacturing",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
