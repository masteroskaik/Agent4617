// Moyens de postuler disponibles pour une offre (selon les données connues).
import { expiration } from "@/lib/format";

const estHttp = (u) => /^https?:\/\//i.test(u || "");

export function moyensPostuler(offre) {
  const moyens = [];
  if (estHttp(offre.application_url)) {
    moyens.push({ id: "lien", label: "Postuler en ligne", detail: "Formulaire de l'employeur", href: offre.application_url });
  }
  if (offre.contact_email) {
    const objet = encodeURIComponent(`Candidature - ${offre.titre || "poste"}`);
    moyens.push({ id: "email", label: "Postuler par e-mail", detail: offre.contact_email, href: `mailto:${offre.contact_email}?subject=${objet}` });
  }
  const chiffres = (offre.whatsapp || "").replace(/\D/g, "");
  if (chiffres.length >= 8) {
    moyens.push({ id: "whatsapp", label: "Écrire sur WhatsApp", detail: offre.whatsapp, href: `https://wa.me/${chiffres}` });
  }
  if (estHttp(offre.source_url)) {
    moyens.push({ id: "source", label: "Voir l'annonce d'origine", detail: "Message ou page source", href: offre.source_url });
  }
  return moyens;
}

export function estExpiree(offre) {
  return expiration(offre)?.texte === "Expirée";
}
