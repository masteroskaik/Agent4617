"use client";

import { useEffect, useRef } from "react";
import { MapPin, Briefcase, Laptop, CalendarDays, Clock, Layers, ArrowRight, FileText, Bookmark } from "lucide-react";
import gsap from "gsap";
import ScoreRing from "@/components/ScoreRing";
import BoutonPostuler from "@/components/BoutonPostuler";
import {
  agePublication, couleurEntreprise, expiration, initiales, NOMS_CATEGORIE, NOMS_PROFIL, pourcent,
} from "@/lib/format";

function Chip({ icon: Icon, children }) {
  return (
    <span className="flex items-center gap-1.5 rounded-full border border-border bg-accent-soft px-3 py-1 text-[12px] font-semibold text-accent-dark">
      {Icon && <Icon size={12} />} {children}
    </span>
  );
}

export default function OfferCard({ offer, onOpen, favori = false, onFavori }) {
  const carte = useRef(null);
  const exp = expiration(offer);
  const score = pourcent(offer.match_score);

  // Lueur qui suit la souris + légère inclinaison 3D (écrans à souris seulement).
  useEffect(() => {
    const el = carte.current;
    const souris = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
    const calme = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!el || !souris) return;
    const bouge = (e) => {
      const r = el.getBoundingClientRect();
      const x = e.clientX - r.left;
      const y = e.clientY - r.top;
      el.style.setProperty("--mx", `${x}px`);
      el.style.setProperty("--my", `${y}px`);
      if (!calme) {
        gsap.to(el, {
          rotateY: (x / r.width - 0.5) * 5, rotateX: -(y / r.height - 0.5) * 5,
          y: -4, transformPerspective: 900, duration: 0.35, ease: "power2.out",
        });
      }
    };
    const quitte = () => gsap.to(el, { rotateX: 0, rotateY: 0, y: 0, duration: 0.5, ease: "power3.out" });
    el.addEventListener("mousemove", bouge);
    el.addEventListener("mouseleave", quitte);
    return () => {
      el.removeEventListener("mousemove", bouge);
      el.removeEventListener("mouseleave", quitte);
    };
  }, []);

  return (
    <article ref={carte} className="glass spotlight group flex flex-col rounded-3xl p-5 will-change-transform">
      <div className="absolute inset-x-6 top-0 h-px bg-gradient-to-r from-transparent via-accent to-transparent opacity-70" />

      <div className="relative flex items-start gap-3">
        <div
          className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl text-sm font-extrabold text-white shadow-lg"
          style={{ background: `linear-gradient(135deg, ${couleurEntreprise(offer.entreprise)}, ${couleurEntreprise(offer.entreprise)}99)` }}
          aria-hidden
        >
          {initiales(offer.entreprise)}
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-[15px] font-bold text-ink">{offer.entreprise || "Entreprise non précisée"}</p>
          {offer.lieu && (
            <p className="mt-0.5 flex items-center gap-1 text-[13px] text-ink-soft">
              <MapPin size={13} /> <span className="truncate">{offer.lieu}</span>
            </p>
          )}
        </div>
        <ScoreRing score={score} />
        {onFavori && (
          <button
            onClick={onFavori}
            aria-label={favori ? "Retirer des enregistrées" : "Enregistrer l'offre"}
            className="rounded-xl p-1.5 text-ink-soft transition-transform hover:scale-125 hover:bg-accent-soft"
          >
            <Bookmark size={18} className={favori ? "fill-accent text-accent" : ""} />
          </button>
        )}
      </div>

      <h3 className="relative mt-4 text-[19px] font-extrabold leading-snug tracking-tight text-ink">
        {offer.titre || "Poste non précisé"}
      </h3>

      <div className="relative mt-3 flex flex-wrap gap-2">
        {offer.categorie && NOMS_CATEGORIE[offer.categorie] && <Chip icon={Layers}>{NOMS_CATEGORIE[offer.categorie]}</Chip>}
        {offer.contract_type && <Chip icon={Briefcase}>{offer.contract_type}</Chip>}
        {offer.work_mode && <Chip icon={Laptop}>{offer.work_mode}</Chip>}
        {offer.experience_level && <Chip>{offer.experience_level}</Chip>}
      </div>

      <div className="relative mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12.5px] text-ink-soft">
        <span className="flex items-center gap-1.5"><CalendarDays size={14} /> {agePublication(offer)}</span>
        {exp && (
          <span className={`flex items-center gap-1.5 font-semibold ${exp.urgent ? "text-danger" : ""}`}>
            <Clock size={14} /> {exp.texte}
          </span>
        )}
      </div>

      {offer.summary && <p className="relative mt-3 line-clamp-2 text-[13.5px] leading-relaxed text-ink-soft">{offer.summary}</p>}

      {offer.stack_technique && (
        <div className="relative mt-3 rounded-2xl border border-border bg-accent-soft px-3.5 py-2.5">
          <p className="text-[11px] font-bold uppercase tracking-wider text-accent-dark">Stack technique</p>
          <p className="mt-0.5 line-clamp-2 text-[13px] text-ink">{offer.stack_technique}</p>
        </div>
      )}

      {offer.profil_conseille && NOMS_PROFIL[offer.profil_conseille] && (
        <p className="relative mt-3 flex items-center gap-1.5 text-[12.5px] text-ink-soft">
          <FileText size={13} /> Profil conseillé : <strong className="text-ink">{NOMS_PROFIL[offer.profil_conseille]}</strong>
        </p>
      )}

      <div className="relative mt-auto grid grid-cols-2 gap-2 pt-5">
        <button onClick={onOpen} className="btn-primary flex items-center justify-center gap-2 rounded-2xl px-4 py-2.5 text-sm font-bold">
          Voir le détail <ArrowRight size={15} className="transition-transform group-hover:translate-x-0.5" />
        </button>
        <BoutonPostuler offer={offer} compact />
      </div>
    </article>
  );
}
