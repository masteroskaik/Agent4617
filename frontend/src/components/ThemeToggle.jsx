"use client";

import { useSyncExternalStore } from "react";
import { Moon, Sun } from "lucide-react";

const CLE = "agent4617:theme";

const abonner = (rappel) => {
  window.addEventListener("theme", rappel);
  return () => window.removeEventListener("theme", rappel);
};
const lire = () => document.documentElement.dataset.theme || "light";

export default function ThemeToggle({ petit = false }) {
  const theme = useSyncExternalStore(abonner, lire, () => "light");
  const basculer = () => {
    const suite = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = suite;
    try {
      localStorage.setItem(CLE, suite);
    } catch {}
    window.dispatchEvent(new Event("theme"));
  };
  return (
    <button
      onClick={basculer}
      aria-label={theme === "dark" ? "Passer au thème clair" : "Passer au thème sombre"}
      className={`glass flex shrink-0 items-center justify-center rounded-full text-ink transition-transform hover:scale-110 ${petit ? "h-9 w-9" : "h-10 w-10"}`}
    >
      {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
    </button>
  );
}
