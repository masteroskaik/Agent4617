"use client";

import { useEffect, useRef, useState } from "react";
import { Search, SlidersHorizontal, X, Globe2, Briefcase, Laptop, ArrowUpDown, RotateCcw } from "lucide-react";
import Dropdown from "@/components/Dropdown";

const CATEGORIES = [["", "Toutes"], ["tech", "Tech / Data"], ["devops", "DevOps"], ["cybersecurite", "Cybersécurité"]];
const CONTRATS = [["", "Tous les contrats"], ["cdi", "CDI"], ["cdd", "CDD"], ["stage", "Stage"], ["alternance", "Alternance"], ["freelance", "Freelance"]];
const MODES = [["", "Tous les modes"], ["teletravail", "Télétravail"], ["hybride", "Hybride"], ["presentiel", "Présentiel"]];
const SOURCES = [["", "Toutes les sources"], ["telegram", "Madagascar (Telegram)"], ["france_travail", "France (France Travail)"]];
const TRIS = [["recent", "Plus récentes"], ["score", "Meilleure adéquation"]];

// Barre fixe en haut de l'écran : recherche + catégories + panneau de filtres.
export default function FilterBar({ filtres, onChange, onReset }) {
  const champ = useRef(null);
  const zone = useRef(null);
  const [panneau, setPanneau] = useState(false);
  const set = (cle) => (valeur) => onChange({ ...filtres, [cle]: valeur });

  const actifs = [filtres.source, filtres.contrat, filtres.workMode, filtres.tri !== "recent" ? "x" : "", filtres.scoreMin > 0 ? "x" : ""].filter(Boolean).length;

  useEffect(() => {
    const touche = (e) => {
      if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        champ.current?.focus();
      }
      if (e.key === "Escape") setPanneau(false);
    };
    const dehors = (e) => !zone.current?.contains(e.target) && setPanneau(false);
    window.addEventListener("keydown", touche);
    document.addEventListener("pointerdown", dehors);
    return () => {
      window.removeEventListener("keydown", touche);
      document.removeEventListener("pointerdown", dehors);
    };
  }, []);

  return (
    <div ref={zone} className="sticky top-3 z-30">
      <div className="glass-strong flex flex-col gap-3 rounded-3xl p-3">
        <div className="flex items-center gap-2">
          <div className="flex flex-1 items-center gap-3 rounded-2xl border border-border bg-surface px-4 py-2.5 transition-shadow focus-within:border-accent focus-within:shadow-[0_0_0_3px_rgb(var(--glow)/0.2)]">
            <Search size={18} className="text-accent" />
            <input
              ref={champ} value={filtres.q} onChange={(e) => set("q")(e.target.value)}
              placeholder="Rechercher un poste, une entreprise, une technologie…"
              className="w-full min-w-0 bg-transparent text-[14.5px] text-ink outline-none placeholder:text-ink-soft"
            />
            {filtres.q ? (
              <button onClick={() => set("q")("")} aria-label="Effacer la recherche" className="rounded-lg p-1 text-ink-soft hover:bg-accent-soft"><X size={15} /></button>
            ) : (
              <kbd className="hidden rounded-md border border-border px-2 py-0.5 text-[11px] font-semibold text-ink-soft sm:block">/</kbd>
            )}
          </div>
          <button
            onClick={() => setPanneau((o) => !o)} aria-expanded={panneau}
            className={`relative flex items-center gap-2 rounded-2xl px-4 py-3 text-[13.5px] font-bold transition-all ${panneau || actifs ? "btn-primary" : "btn-ghost text-ink"}`}
          >
            <SlidersHorizontal size={16} /> <span className="hidden sm:inline">Filtres</span>
            {actifs > 0 && <span className="flex h-5 min-w-5 items-center justify-center rounded-full bg-white px-1 text-[11px] font-extrabold text-accent">{actifs}</span>}
          </button>
        </div>

        <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-0.5">
          {CATEGORIES.map(([v, l]) => (
            <button
              key={v} onClick={() => set("categorie")(v)}
              className={`shrink-0 rounded-full px-4 py-1.5 text-[13px] font-semibold transition-all ${
                filtres.categorie === v ? "btn-primary" : "border border-border bg-surface text-ink-soft hover:bg-accent-soft hover:text-ink"
              }`}
            >
              {l}
            </button>
          ))}
        </div>
      </div>

      {panneau && (
        <div className="pop glass-strong absolute left-0 right-0 top-full mt-2 grid gap-4 rounded-3xl p-5 sm:grid-cols-2 lg:grid-cols-4">
          <Dropdown titre="Source" icon={Globe2} value={filtres.source} onChange={set("source")} options={SOURCES} />
          <Dropdown titre="Contrat" icon={Briefcase} value={filtres.contrat} onChange={set("contrat")} options={CONTRATS} />
          <Dropdown titre="Mode de travail" icon={Laptop} value={filtres.workMode} onChange={set("workMode")} options={MODES} />
          <Dropdown titre="Trier par" icon={ArrowUpDown} value={filtres.tri} onChange={set("tri")} options={TRIS} />
          <div className="sm:col-span-2 lg:col-span-3">
            <span className="mb-1.5 flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-ink-soft">
              Score minimum <span className="text-[13px] normal-case tracking-normal text-accent">{filtres.scoreMin}%</span>
            </span>
            <input type="range" min="0" max="100" step="5" value={filtres.scoreMin} onChange={(e) => set("scoreMin")(Number(e.target.value))} className="h-2 w-full" />
          </div>
          <button onClick={onReset} className="btn-ghost flex items-center justify-center gap-2 self-end rounded-2xl px-4 py-2.5 text-[13px] font-bold text-ink">
            <RotateCcw size={15} /> Réinitialiser
          </button>
        </div>
      )}
    </div>
  );
}
