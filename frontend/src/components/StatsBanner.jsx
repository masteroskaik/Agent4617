"use client";

import { useEffect, useRef } from "react";
import useSWR from "swr";
import gsap from "gsap";
import { Briefcase, TrendingUp, Zap } from "lucide-react";
import { fetchStats } from "@/lib/api";

// Nombre qui « monte » jusqu'à sa valeur.
function Compteur({ valeur, suffixe = "" }) {
  const ref = useRef(null);
  useEffect(() => {
    if (valeur == null || !ref.current) return;
    const o = { v: 0 };
    const tween = gsap.to(o, {
      v: valeur, duration: 1.3, ease: "power3.out",
      onUpdate: () => { if (ref.current) ref.current.textContent = Math.round(o.v) + suffixe; },
    });
    return () => tween.kill();
  }, [valeur, suffixe]);
  return <span ref={ref}>{valeur == null ? "–" : `0${suffixe}`}</span>;
}

function Mini({ icon: Icon, valeur, suffixe, label, teinte }) {
  return (
    <div className="flex items-center gap-3 px-3 sm:px-4">
      <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl ${teinte}`}><Icon size={18} /></div>
      <div>
        <p className="text-2xl font-extrabold leading-none tracking-tight text-ink tabular-nums"><Compteur valeur={valeur} suffixe={suffixe} /></p>
        <p className="mt-1 text-[11.5px] font-medium leading-tight text-ink-soft">{label}</p>
      </div>
    </div>
  );
}

export default function StatsBanner() {
  const { data } = useSWR("stats", fetchStats);
  const moyenne = data?.adequation_moyenne == null ? null : Math.round(data.adequation_moyenne * 100);
  return (
    <div className="flex divide-x divide-border rounded-2xl border border-border bg-surface py-3">
      <Mini icon={Briefcase} valeur={data?.offres_valables} label="Offres valables" teinte="bg-accent-soft text-accent" />
      <Mini icon={TrendingUp} valeur={moyenne} suffixe="%" label="Adéquation moy." teinte="bg-emerald-500/15 text-emerald-500" />
      <Mini icon={Zap} valeur={data?.nouvelles_7_jours} label="Nouvelles (7 j)" teinte="bg-amber-500/15 text-amber-500" />
    </div>
  );
}
