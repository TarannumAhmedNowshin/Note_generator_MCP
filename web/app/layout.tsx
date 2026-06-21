import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Note Generator",
  description: "Turn YouTube videos into curated study notes.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
