"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import useSWR from "swr";
import { Briefcase, FilePlus2, Bookmark, Info } from "lucide-react";
import { fetchHealth } from "@/lib/api";
import Logo from "@/components/Logo";
import ThemeToggle from "@/components/ThemeToggle";

const LIENS = [
  { href: "/", label: "Offres", court: "Offres", icon: Briefcase },
  { href: "/importer", label: "Importer une offre", court: "Importer", icon: FilePlus2 },
  { href: "/enregistrees", label: "Enregistrées", court: "Favoris", icon: Bookmark },
  { href: "/a-propos", label: "À propos", court: "À propos", icon: Info },
];

function Statut() {
  const { data, error } = useSWR("health", fetchHealth, { refreshInterval: 60000 });
  const enLigne = data && !error;
  return (
    <div className="flex items-center gap-2.5 text-[13px] font-medium text-ink-soft">
      <span className={`h-2.5 w-2.5 rounded-full ${enLigne ? "pulse-dot bg-emerald-400" : "bg-red-400"}`} />
      {enLigne ? "En ligne" : "Hors ligne"}
    </div>
  );
}

export default function Sidebar() {
  const chemin = usePathname();
  const actif = (href) => (href === "/" ? chemin === "/" || chemin.startsWith("/offres") : chemin.startsWith(href));

  return (
    <>
      <aside className="glass-strong fixed bottom-4 left-4 top-4 z-20 hidden w-60 flex-col rounded-3xl p-4 lg:flex">
        <Link href="/" className="mb-7 flex items-center gap-3 px-2 pt-2">
          <Logo size={46} className="drop-shadow-[0_6px_14px_rgb(var(--glow)/0.45)]" />
          <span className="text-[19px] font-extrabold leading-tight tracking-tight text-ink">Agent<br /><span className="gradient-text">4617</span></span>
        </Link>
        <nav className="flex flex-col gap-1.5">
          {LIENS.map(({ href, label, icon: Icon }) => (
            <Link
              key={href} href={href}
              className={`flex items-center gap-3 rounded-2xl px-4 py-3 text-sm font-semibold transition-all ${
                actif(href) ? "btn-primary" : "text-ink-soft hover:bg-accent-soft hover:text-ink"
              }`}
            >
              <Icon size={18} /> {label}
            </Link>
          ))}
        </nav>
        <div className="mt-auto flex items-center justify-between rounded-2xl border border-border bg-accent-soft p-3">
          <Statut />
          <ThemeToggle className="!h-9 !w-9" />
        </div>
      </aside>

      <nav className="glass-strong fixed inset-x-3 bottom-3 z-20 flex items-center rounded-3xl p-1.5 pb-[calc(0.375rem+env(safe-area-inset-bottom))] lg:hidden">
        {LIENS.map(({ href, court, icon: Icon }) => (
          <Link
            key={href} href={href}
            className={`flex flex-1 flex-col items-center gap-0.5 rounded-2xl py-2 text-[11px] font-semibold transition-all ${actif(href) ? "btn-primary" : "text-ink-soft"}`}
          >
            <Icon size={19} /> {court}
          </Link>
        ))}
        <ThemeToggle className="mx-1 !h-11 !w-11 shrink-0" />
      </nav>
    </>
  );
}
