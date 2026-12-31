import type { Metadata } from "next";
import { Archivo } from "next/font/google";
import Shell from "@/components/Shell";
import "./globals.css";

const archivo = Archivo({ subsets: ["latin", "latin-ext"], axes: ["wdth"], variable: "--font" });

export const metadata: Metadata = {
  title: "KariyerRadarı: Yeni iş ilanları her gün sana gelsin",
  description:
    "LinkedIn, Indeed, İTÜ Arı Teknokent ve Boğaziçi Kariyer'deki yeni ilanları her gün Telegram veya e-postayla gönderir, CV'ne uygun olanları öne alır. Ücretsiz ve açık kaynak.",
  openGraph: {
    title: "KariyerRadarı",
    description: "Yeni iş ilanları her gün Telegram'ına veya e-postana gelsin.",
    type: "website",
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="tr" className={archivo.variable}>
      <body><Shell>{children}</Shell></body>
    </html>
  );
}
