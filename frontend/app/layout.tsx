import type { Metadata } from "next";
import "./styles.css";

export const metadata: Metadata = {
  title: "Document Search MVP",
  description: "Tenant-aware distributed document search prototype",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

