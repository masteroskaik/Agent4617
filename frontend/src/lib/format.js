// Fonctions d'affichage partagées par les composants.

export function initiales(nom) {
  if (!nom) return "?";
  const mots = nom.trim().split(/\s+/).filter(Boolean);
  return (mots.length > 1 ? mots[0][0] + mots[1][0] : mots[0].slice(0, 2)).toUpperCase();
}

// Couleur stable par entreprise (même nom = même couleur).
export function couleurEntreprise(nom) {
  const palette = ["#1f6fe0", "#0f8b8d", "#6a4fd8", "#c2410c", "#0e7490", "#4d7c0f", "#be185d"];
  let h = 0;
  for (const c of nom || "") h = (h * 31 + c.charCodeAt(0)) % 997;
  return palette[h % palette.length];
}

export function pourcent(score) {
  return score == null ? null : Math.round(score * 100);
}

export function agePublication(offre) {
  const date = new Date(offre.published_at || offre.created_at);
  const jours = Math.floor((Date.now() - date.getTime()) / 86400000);
  if (jours <= 0) return "Publié aujourd'hui";
  return `Publié il y a ${jours} jour${jours > 1 ? "s" : ""}`;
}

// Retourne { texte, urgent } ou null si aucune date limite exploitable.
export function expiration(offre) {
  if (!offre.application_deadline) return null;
  const limite = new Date(offre.application_deadline);
  if (Number.isNaN(limite.getTime())) return null;
  const jours = Math.ceil((limite.getTime() - Date.now()) / 86400000);
  if (jours < 0) return { texte: "Expirée", urgent: true };
  if (jours === 0) return { texte: "Expire aujourd'hui", urgent: true };
  return { texte: `Expire dans ${jours} jour${jours > 1 ? "s" : ""}`, urgent: jours <= 7 };
}

export const NOMS_CATEGORIE = {
  tech: "Tech / Data",
  devops: "DevOps",
  cybersecurite: "Cybersécurité",
};

export const NOMS_PROFIL = {
  ia: "CV IA",
  data: "CV Data",
  mobile_web: "CV Mobile/Web",
  devops_cyber: "CV DevOps/Cyber",
};
