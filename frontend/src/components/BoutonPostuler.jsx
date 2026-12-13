"use client";

import { useState } from "react";
import { Send, ChevronDown, Ban, ExternalLink } from "lucide-react";
import { estExpiree, moyensPostuler } from "@/lib/postuler";

// compact : bouton unique de carte ; sinon, liste complète des moyens.
export default function BoutonPostuler({ offer, compact = false }) {
  const [ouvert, setOuvert] = useState(false);
  const moyens = moyensPostuler(offer);

  if (estExpiree(offer)) {
    return (
      <span className="flex w-full items-center justify-center gap-2 rounded-xl border border-border bg-bg px-4 py-2.5 text-sm font-semibold text-ink-soft">
        <Ban size={15} /> Offre expirée
      </span>
    );
  }
  if (moyens.length === 0) {
    return (
      <span className="flex w-full items-center justify-center rounded-xl border border-dashed border-border px-4 py-2.5 text-center text-[12.5px] text-ink-soft">
        Aucun contact trouvé : consulte l&apos;annonce d&apos;origine
      </span>
    );
  }

  if (!compact) {
    return (
      <div className="flex flex-col gap-2">
        {moyens.map((m, i) => (
          <a
            key={m.id} href={m.href} target="_blank" rel="noopener noreferrer"
            className={`flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-semibold ${i === 0 ? "btn-primary" : "glass text-ink hover:bg-accent-soft"}`}
          >
            <Send size={16} />
            <span className="flex-1">{m.label}<span className={`block text-[12px] font-normal ${i === 0 ? "text-white/80" : "text-ink-soft"}`}>{m.detail}</span></span>
            <ExternalLink size={14} />
          </a>
        ))}
      </div>
    );
  }

  if (moyens.length === 1) {
    return (
      <a href={moyens[0].href} target="_blank" rel="noopener noreferrer" className="flex w-full items-center justify-center gap-2 rounded-xl border border-accent px-4 py-2.5 text-sm font-semibold text-accent hover:bg-accent-soft">
        <Send size={15} /> {moyens[0].id === "source" ? "Annonce" : "Postuler"}
      </a>
    );
  }
  return (
    <div className="relative w-full">
      <button onClick={() => setOuvert((o) => !o)} className="flex w-full items-center justify-center gap-2 rounded-xl border border-accent px-4 py-2.5 text-sm font-semibold text-accent hover:bg-accent-soft">
        <Send size={15} /> Postuler <ChevronDown size={14} />
      </button>
      {ouvert && (
        <div className="absolute bottom-full left-0 right-0 z-10 mb-2 overflow-hidden rounded-xl glass shadow-lg">
          {moyens.map((m) => (
            <a key={m.id} href={m.href} target="_blank" rel="noopener noreferrer" onClick={() => setOuvert(false)} className="block px-4 py-2.5 text-[13px] font-semibold text-ink hover:bg-accent-soft">
              {m.label}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
