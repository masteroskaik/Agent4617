"use client";

import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import Sidebar from "@/components/Sidebar";
import AssistantPanel from "@/components/AssistantPanel";

// Cadre commun : fond aurore, navigation, assistant IA flottant.
// offreId : l'assistant parle de cette offre (page de détail).
export default function AppShell({ children, offreId = null }) {
  const [ouvert, setOuvert] = useState(false);

  // Raccourci : Ctrl+J (ou Cmd+J) ouvre l'assistant.
  useEffect(() => {
    const touche = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "j") {
        e.preventDefault();
        setOuvert((o) => !o);
      }
    };
    window.addEventListener("keydown", touche);
    return () => window.removeEventListener("keydown", touche);
  }, []);

  return (
    <div className="min-h-screen lg:pl-[17.5rem]">
      <div className="aurora" aria-hidden><i /><i /><i /></div>
      <Sidebar />
      <div className="fade-up">{children}</div>

      {!ouvert && (
        <button
          onClick={() => setOuvert(true)}
          aria-label="Ouvrir l'assistant IA"
          title="Assistant IA (Ctrl+J)"
          className="btn-primary fab-ring flotte group fixed bottom-24 right-4 z-20 flex h-14 items-center gap-2.5 rounded-full px-4 lg:bottom-6 lg:right-6 lg:px-5"
        >
          <Sparkles size={22} className="transition-transform duration-500 group-hover:rotate-12 group-hover:scale-110" />
          <span className="hidden text-sm font-bold lg:inline">{offreId ? "Question sur cette offre" : "Assistant IA"}</span>
        </button>
      )}
      <AssistantPanel ouvert={ouvert} onClose={() => setOuvert(false)} offreId={offreId} />
    </div>
  );
}
