// URL de l'API, injectable au build/déploiement sans toucher au code :
// déclare NEXT_PUBLIC_API_BASE_URL dans les Environment Variables du
// projet Vercel (ou dans .env.local en développement).
const BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export class ApiError extends Error {
  constructor(message, statusCode) {
    super(message);
    this.name = "ApiError";
    this.statusCode = statusCode;
  }
}

function buildUrl(path, query = {}) {
  const url = new URL(BASE_URL + path);
  Object.entries(query).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, value);
    }
  });
  return url.toString();
}

/**
 * Récupère les offres pertinentes (filtres, recherche, tri) et leur total.
 * Retourne { offers, total }.
 */
export async function fetchOffers({
  categorie,
  q,
  lieu,
  contrat,
  workMode,
  source,
  scoreMin,
  tri,
  actives = true,
  skip = 0,
  limit = 20,
} = {}) {
  const response = await fetch(
    buildUrl("/offers", {
      categorie,
      q,
      lieu,
      contrat,
      work_mode: workMode,
      source,
      score_min: scoreMin > 0 ? scoreMin : undefined,
      tri,
      actives: actives ? "true" : undefined,
      skip,
      limit,
    })
  );
  if (!response.ok) {
    throw new ApiError("Impossible de charger les offres.", response.status);
  }
  const offers = await response.json();
  const total = Number(response.headers.get("X-Total-Count")) || offers.length;
  return { offers, total };
}

/** Chiffres du bandeau : offres valables, adéquation moyenne, nouvelles. */
export async function fetchStats() {
  const response = await fetch(buildUrl("/offers/stats"));
  if (!response.ok) {
    throw new ApiError("Impossible de charger les statistiques.", response.status);
  }
  return response.json();
}

/** Vérifie que le serveur répond (voyant « En ligne »). */
export async function fetchHealth() {
  const response = await fetch(buildUrl("/health"));
  if (!response.ok) throw new ApiError("Serveur indisponible.", response.status);
  return response.json();
}

/**
 * Pose une question à l'assistant. `historique` : [{role, contenu}].
 * `offreId` : parler d'une offre précise (sinon, recherche dans les offres).
 */
export async function askAssistant({ message, historique = [], offreId, password }) {
  const response = await fetch(buildUrl("/assistant"), {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Docs-Password": password },
    body: JSON.stringify({ message, historique, offre_id: offreId ?? null }),
  });
  if (response.status === 401) throw new ApiError("Mot de passe incorrect.", 401);
  if (response.status === 429) {
    throw new ApiError("Limite quotidienne de l'assistant atteinte.", 429);
  }
  if (response.status === 503) {
    throw new ApiError("L'assistant n'est pas configuré sur le serveur.", 503);
  }
  if (!response.ok) {
    throw new ApiError("L'assistant est indisponible, réessaie.", response.status);
  }
  return (await response.json()).reponse;
}

export async function fetchOffer(id) {
  const response = await fetch(buildUrl(`/offers/${id}`));
  if (response.status === 404) {
    throw new ApiError("Cette offre est introuvable ou a été retirée.", 404);
  }
  if (!response.ok) {
    throw new ApiError("Impossible de charger l'offre.", response.status);
  }
  return response.json();
}

/**
 * Déclenche la génération CV + lettre pour une offre.
 * Retourne un Blob (.zip) prêt à être téléchargé.
 */
export async function generateDocuments(offerId, password) {
  const response = await fetch(buildUrl(`/offers/${offerId}/documents`), {
    method: "POST",
    headers: { "X-Docs-Password": password },
  });

  if (response.status === 401) {
    throw new ApiError("Mot de passe incorrect.", 401);
  }
  if (response.status === 404) {
    throw new ApiError("Cette offre est introuvable.", 404);
  }
  if (!response.ok) {
    throw new ApiError("La génération a échoué. Réessaie dans un instant.", response.status);
  }
  return response.blob();
}

/** Déclenche le téléchargement d'un Blob dans le navigateur. */
export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

/** Prépare une candidature à partir d'un texte et/ou d'une image d'annonce. */
export async function prepareApplication({ texte, image, titre, entreprise, destinataire, profil, password }) {
  const form = new FormData();
  if (texte) form.set("texte", texte);
  if (image) form.set("image", image);
  if (titre) form.set("titre", titre);
  if (entreprise) form.set("entreprise", entreprise);
  if (destinataire) form.set("destinataire", destinataire);
  if (profil) form.set("profil", profil);
  const response = await fetch(buildUrl("/candidatures/preparer"), {
    method: "POST",
    headers: { "X-Docs-Password": password },
    body: form,
  });
  if (response.status === 401) throw new ApiError("Mot de passe incorrect.", 401);
  if (!response.ok) {
    let detail = "La préparation a échoué. Réessaie dans un instant.";
    try {
      const corps = await response.json();
      if (typeof corps.detail === "string") detail = corps.detail;
    } catch {}
    throw new ApiError(detail, response.status);
  }
  return response.json();
}

/** Télécharge le ZIP (CV, lettre, message, .eml) d'une candidature préparée. */
export async function downloadApplication(id, password) {
  const response = await fetch(buildUrl(`/candidatures/${id}/documents`), {
    headers: { "X-Docs-Password": password },
  });
  if (!response.ok) {
    throw new ApiError("Les documents ont expiré. Prépare à nouveau la candidature.", response.status);
  }
  return response.blob();
}

/** Envoie la candidature par e-mail (si le serveur a un SMTP configuré). */
export async function sendApplication(id, { destinataire, objet, corps }, password) {
  const response = await fetch(buildUrl(`/candidatures/${id}/envoyer`), {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Docs-Password": password },
    body: JSON.stringify({ destinataire, objet, corps }),
  });
  if (response.status === 401) throw new ApiError("Mot de passe incorrect.", 401);
  if (!response.ok) {
    let detail = "L'envoi a échoué.";
    try {
      const d = (await response.json()).detail;
      if (typeof d === "string") detail = d;
    } catch {}
    throw new ApiError(detail, response.status);
  }
  return response.json();
}

/** Importe une offre (texte et/ou image) : elle devient une offre comme les autres. */
export async function importOffer({ texte, image, password }) {
  const form = new FormData();
  if (texte) form.set("texte", texte);
  if (image) form.set("image", image);
  const response = await fetch(buildUrl("/offers/import"), {
    method: "POST",
    headers: { "X-Docs-Password": password },
    body: form,
  });
  if (response.status === 401) throw new ApiError("Mot de passe incorrect.", 401);
  if (!response.ok) {
    let detail = "L'analyse a échoué. Réessaie dans un instant.";
    try {
      const corps = await response.json();
      if (typeof corps.detail === "string") detail = corps.detail;
    } catch {}
    throw new ApiError(detail, response.status);
  }
  return response.json();
}
