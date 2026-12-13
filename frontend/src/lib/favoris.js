"use client";

import { useCallback, useMemo, useSyncExternalStore } from "react";

const CLE = "agent4617:favoris";
const EVENEMENT = "favoris";

// Le « snapshot » est le texte brut stocké : une chaîne est comparée par
// valeur, ce qui évite les rendus en boucle.
function snapshot() {
  try {
    return localStorage.getItem(CLE) || "[]";
  } catch {
    return "[]";
  }
}

function abonner(rappel) {
  window.addEventListener("storage", rappel);
  window.addEventListener(EVENEMENT, rappel);
  return () => {
    window.removeEventListener("storage", rappel);
    window.removeEventListener(EVENEMENT, rappel);
  };
}

function analyser(texte) {
  try {
    const ids = JSON.parse(texte);
    return Array.isArray(ids) ? ids.filter((i) => Number.isInteger(i)) : [];
  } catch {
    return [];
  }
}

// Offres enregistrées, gardées dans le navigateur (localStorage).
export function useFavoris() {
  const brut = useSyncExternalStore(abonner, snapshot, () => "[]");
  const ids = useMemo(() => analyser(brut), [brut]);

  const basculer = useCallback((id) => {
    const actuels = analyser(snapshot());
    const suite = actuels.includes(id) ? actuels.filter((i) => i !== id) : [id, ...actuels];
    try {
      localStorage.setItem(CLE, JSON.stringify(suite));
    } catch {}
    window.dispatchEvent(new Event(EVENEMENT));
  }, []);

  return { ids, estFavori: (id) => ids.includes(id), basculer };
}
