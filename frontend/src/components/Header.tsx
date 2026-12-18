"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import Icon, { type IconName } from "./Icon";

const PAGES: { href: string; label: string; icon: IconName; match: (p: string) => boolean }[] = [
  { href: "/", label: "Scan", icon: "scan", match: (p) => p === "/" },
  { href: "/library/", label: "Cards", icon: "cards", match: (p) => p.startsWith("/library") || p.startsWith("/card") },
  { href: "/database/", label: "Database", icon: "db", match: (p) => p.startsWith("/database") },
];

function ThemeButton() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const t = document.documentElement.dataset.theme;
    setDark(t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
  }, []);
  const toggle = () => {
    const next = dark ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("theme", next);
    } catch {
      /* private mode */
    }
    setDark(!dark);
  };
  const label = dark ? "Switch to light theme" : "Switch to dark theme";
  return (
    <button className="icon-btn" type="button" onClick={toggle} aria-label={label} title={label}>
      <Icon name={dark ? "sun" : "moon"} />
    </button>
  );
}

export default function Header() {
  const path = usePathname() || "/";
  const links = PAGES.map((p) => (
    <Link key={p.href} href={p.href} aria-current={p.match(path) ? "page" : undefined}>
      <Icon name={p.icon} />
      {p.label}
    </Link>
  ));
  return (
    <>
      <header className="top">
        <div className="wrap">
          <Link className="brand" href="/">
            <span className="logo"><Icon name="cards" /></span>
            CardVault
          </Link>
          <nav className="nav" aria-label="Main">{links}</nav>
          <ThemeButton />
        </div>
      </header>
      <nav className="tabbar" aria-label="Main">{links}</nav>
    </>
  );
}
