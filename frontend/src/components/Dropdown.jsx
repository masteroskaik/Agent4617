"use client";

import { useEffect, useId, useRef, useState } from "react";
import { Check, ChevronDown } from "lucide-react";

// Liste déroulante personnalisée (clavier : flèches, Entrée, Échap, Début/Fin).
export default function Dropdown({ titre, value, onChange, options, icon: Icon }) {
  const id = useId();
  const racine = useRef(null);
  const [ouvert, setOuvert] = useState(false);
  const [actif, setActif] = useState(0);

  const indexChoisi = Math.max(0, options.findIndex(([v]) => v === value));
  const libelle = options[indexChoisi]?.[1] ?? "";

  // Un clic en dehors ferme la liste.
  useEffect(() => {
    if (!ouvert) return;
    const dehors = (e) => !racine.current?.contains(e.target) && setOuvert(false);
    document.addEventListener("pointerdown", dehors);
    return () => document.removeEventListener("pointerdown", dehors);
  }, [ouvert]);

  const ouvrir = () => {
    setActif(indexChoisi);
    setOuvert(true);
  };
  const choisir = (v) => {
    onChange(v);
    setOuvert(false);
  };

  const clavier = (e) => {
    if (!ouvert) {
      if (["ArrowDown", "ArrowUp", "Enter", " "].includes(e.key)) {
        e.preventDefault();
        ouvrir();
      }
      return;
    }
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      setOuvert(false);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      setActif((i) => (i + 1) % options.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActif((i) => (i - 1 + options.length) % options.length);
    } else if (e.key === "Home") {
      e.preventDefault();
      setActif(0);
    } else if (e.key === "End") {
      e.preventDefault();
      setActif(options.length - 1);
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      choisir(options[actif][0]);
    } else if (e.key === "Tab") {
      setOuvert(false);
    }
  };

  return (
    <div ref={racine} className="relative">
      {titre && <span className="mb-1.5 block text-[11px] font-bold uppercase tracking-wider text-ink-soft">{titre}</span>}
      <button
        type="button" role="combobox" aria-expanded={ouvert} aria-controls={`${id}-liste`} aria-haspopup="listbox"
        onClick={() => (ouvert ? setOuvert(false) : ouvrir())} onKeyDown={clavier}
        className={`flex w-full items-center gap-2.5 rounded-2xl border px-4 py-2.5 text-left text-[13.5px] font-semibold text-ink transition-all ${
          ouvert ? "border-accent bg-accent-soft shadow-[0_0_0_3px_rgb(var(--glow)/0.18)]" : "border-border bg-surface hover:bg-accent-soft"
        }`}
      >
        {Icon && <Icon size={16} className="shrink-0 text-accent" />}
        <span className="flex-1 truncate">{libelle}</span>
        <ChevronDown size={16} className={`shrink-0 text-ink-soft transition-transform duration-200 ${ouvert ? "rotate-180 text-accent" : ""}`} />
      </button>

      {ouvert && (
        <ul
          id={`${id}-liste`} role="listbox" aria-label={titre}
          className="pop absolute left-0 right-0 top-full z-50 mt-2 max-h-72 min-w-[12rem] overflow-auto rounded-2xl border border-border bg-[var(--surface-solid)] p-1.5 shadow-2xl"
        >
          {options.map(([v, l], i) => {
            const choisi = v === value;
            return (
              <li
                key={v} id={`${id}-o${i}`} role="option" aria-selected={choisi}
                onMouseEnter={() => setActif(i)} onClick={() => choisir(v)}
                className={`flex cursor-pointer items-center gap-2 rounded-xl px-3 py-2.5 text-[13.5px] transition-colors ${
                  i === actif ? "bg-accent-soft text-ink" : "text-ink-soft"
                } ${choisi ? "font-bold text-accent-dark" : "font-medium"}`}
              >
                <span className="flex-1">{l}</span>
                {choisi && <Check size={15} className="text-accent" />}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
