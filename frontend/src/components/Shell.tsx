"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

export const GITHUB_URL = "https://github.com/BatuhanBilgili/KariyerRadari";

const LINKS = [
  { href: "/dashboard/", label: "İlanlarım" },
  { href: "/cv-builder/", label: "CV hazırla" },
  { href: "/setup/", label: "Kurulum" },
];

/** Bütün sayfaların ortak üst menüsü ve alt bilgisi. */
export default function Shell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  return (
    <>
      <header className="site-header">
        <nav className="wrap" aria-label="Ana menü">
          <Link href="/" className="logo">KariyerRadarı</Link>
          <ul>
            {LINKS.map(({ href, label }) => (
              <li key={href}>
                <Link href={href} aria-current={pathname.startsWith(href.slice(0, -1)) ? "page" : undefined}>
                  {label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main>{children}</main>
      <footer className="site-footer">
        <div className="wrap">
          <p>KariyerRadarı açık kaynaklıdır. İlan siteleriyle bağlantısı yoktur.</p>
          <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer">GitHub</a>
        </div>
      </footer>
    </>
  );
}
