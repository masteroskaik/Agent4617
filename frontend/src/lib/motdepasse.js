"use client";

import { useCallback, useSyncExternalStore } from "react";

const CLE = "agent4617:mdp";
const abonner = (rappel) => {
  window.addEventListener("mdp", rappel);
  return () => window.removeEventListener("mdp", rappel);
};
const lire = () => {
  try {
    return sessionStorage.getItem(CLE) || "";
  } catch {
    return "";
  }
};

// Mot de passe du serveur, gardé le temps de la session du navigateur
// (jamais écrit sur le disque) pour ne le demander qu'une fois.
export function useMotDePasse() {
  const mdp = useSyncExternalStore(abonner, lire, () => "");
  const definir = useCallback((valeur) => {
    try {
      if (valeur) sessionStorage.setItem(CLE, valeur);
      else sessionStorage.removeItem(CLE);
    } catch {}
    window.dispatchEvent(new Event("mdp"));
  }, []);
  return [mdp, definir];
}
