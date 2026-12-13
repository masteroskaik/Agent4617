"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import useSWR from "swr";
import {
  ArrowLeft, Briefcase, MapPin, Laptop, CalendarDays, Clock, FileText, Bookmark, Banknote,
  GraduationCap, Hourglass, Newspaper, ListChecks, Gift, Layers, Mail, Phone, Target, Wrench,
  AlertTriangle, Share2,
} from "lucide-react";
import { fetchOffer } from "@/lib/api";
import AppShell from "@/components/AppShell";
import ScoreRing from "@/components/ScoreRing";
import BoutonPostuler from "@/components/BoutonPostuler";
import GenerateDocumentsModal from "@/components/GenerateDocumentsModal";
import { useFavoris } from "@/lib/favoris";
import { estExpiree } from "@/lib/postuler";
import {
  agePublication, couleurEntreprise, expiration, initiales, NOMS_CATEGORIE, NOMS_PROFIL, pourcent,
} from "@/lib/format";

// Découpe un texte « Docker, Kubernetes · Python » en petites pastilles.
const enListe = (texte) =>
  (texte || "").split(/[,;·•\n|]/).map((t) => t.trim()).filter(Boolean);

function Section({ icon: Icon, titre, children }) {
  return (
    <section className="glass rounded-3xl p-5">
      <h2 className="flex items-center gap-2 text-[15px] font-bold text-ink">
        <Icon size={17} className="text-accent" /> {titre}
      </h2>
      <div className="mt-3">{children}</div>
    </section>
  );
}

const Texte = ({ children }) => (
  <p className="whitespace-pre-line text-[14.5px] leading-relaxed text-ink">{children}</p>
);

export default function OfferDetail({ id }) {
  const router = useRouter();
  const [modalOpen, setModalOpen] = useState(false);
  const [copie, setCopie] = useState(false);
  const { estFavori, basculer } = useFavoris();
  const { data: offer, error } = useSWR(["offer", id], () => fetchOffer(id));

  const exp = offer ? expiration(offer) : null;
  const score = offer ? pourcent(offer.match_score) : null;
  const stack = enListe(offer?.stack_technique);
  const infos = offer
    ? [
        offer.contract_type && { icon: Briefcase, label: "Contrat", value: offer.contract_type },
        offer.duration && { icon: Hourglass, label: "Durée", value: offer.duration },
        offer.salary && { icon: Banknote, label: "Salaire", value: offer.salary },
        offer.experience_level && { icon: Target, label: "Expérience", value: offer.experience_level },
        offer.education_level && { icon: GraduationCap, label: "Niveau d'études", value: offer.education_level },
        offer.work_mode && { icon: Laptop, label: "Mode de travail", value: offer.work_mode },
      ].filter(Boolean)
    : [];
  const contacts = offer
    ? [
        offer.contact_email && { icon: Mail, value: offer.contact_email },
        offer.contact_phone && { icon: Phone, value: offer.contact_phone },
        offer.whatsapp && { icon: Phone, value: `WhatsApp : ${offer.whatsapp}` },
      ].filter(Boolean)
    : [];

  const partager = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopie(true);
      setTimeout(() => setCopie(false), 2000);
    } catch {}
  };

  return (
    <AppShell offreId={offer?.id ?? null}>
      <main className="mx-auto max-w-6xl px-4 pb-28 pt-6 sm:px-6 lg:pb-10">
        <button onClick={() => router.back()} className="mb-4 flex items-center gap-2 text-sm font-semibold text-ink-soft hover:text-ink">
          <ArrowLeft size={17} /> Retour aux offres
        </button>

        {error && (
          <div className="glass rounded-3xl p-8 text-center">
            <p className="text-ink-soft">{error.message}</p>
            <button onClick={() => router.push("/")} className="mt-4 rounded-xl px-5 py-2.5 text-sm font-semibold btn-primary">Voir les offres</button>
          </div>
        )}

        {!offer && !error && (
          <div className="flex justify-center py-24">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-accent border-t-transparent" />
          </div>
        )}

        {offer && (
          <div className="grid gap-5 lg:grid-cols-[1fr_320px]">
            <div className="flex flex-col gap-5">
              <header className="rounded-2xl glass bg-gradient-to-br from-accent-soft to-transparent p-5 sm:p-6">
                <div className="flex items-start gap-4">
                  <div
                    className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl text-lg font-bold text-white"
                    style={{ backgroundColor: couleurEntreprise(offer.entreprise) }}
                    aria-hidden
                  >
                    {initiales(offer.entreprise)}
                  </div>
                  <div className="min-w-0 flex-1">
                    <h1 className="text-2xl font-extrabold tracking-tight text-ink sm:text-3xl">{offer.titre || "Poste non précisé"}</h1>
                    <p className="mt-1 text-[15px] font-semibold text-accent-dark">{offer.entreprise || "Entreprise non précisée"}</p>
                  </div>
                  <ScoreRing score={score} size={64} />
                </div>

                <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm text-ink-soft">
                  {offer.lieu && <span className="flex items-center gap-1.5"><MapPin size={15} /> {offer.lieu}</span>}
                  {offer.categorie && NOMS_CATEGORIE[offer.categorie] && (
                    <span className="flex items-center gap-1.5"><Layers size={15} /> {NOMS_CATEGORIE[offer.categorie]}</span>
                  )}
                  <span className="flex items-center gap-1.5"><CalendarDays size={15} /> {agePublication(offer)}</span>
                  {exp && (
                    <span className={`flex items-center gap-1.5 font-semibold ${exp.urgent ? "text-danger" : ""}`}><Clock size={15} /> {exp.texte}</span>
                  )}
                </div>

                {estExpiree(offer) && (
                  <p className="mt-4 flex items-center gap-2 rounded-xl bg-danger/10 px-4 py-2.5 text-[13px] font-semibold text-danger">
                    <AlertTriangle size={16} /> La date limite est dépassée. Vérifie l&apos;annonce d&apos;origine avant d&apos;envoyer quoi que ce soit.
                  </p>
                )}
              </header>

              {offer.summary && <Section icon={Newspaper} titre="Résumé"><Texte>{offer.summary}</Texte></Section>}

              {offer.missions && <Section icon={Target} titre="Missions"><Texte>{offer.missions}</Texte></Section>}

              {stack.length > 0 && (
                <Section icon={Wrench} titre="Stack technique">
                  <div className="flex flex-wrap gap-2">
                    {stack.map((t) => (
                      <span key={t} className="rounded-full bg-accent-soft px-3 py-1 text-[13px] font-semibold text-accent-dark">{t}</span>
                    ))}
                  </div>
                </Section>
              )}

              {offer.soft_skills && <Section icon={ListChecks} titre="Compétences attendues"><Texte>{offer.soft_skills}</Texte></Section>}
              {offer.benefits && <Section icon={Gift} titre="Avantages"><Texte>{offer.benefits}</Texte></Section>}
            </div>

            <aside className="flex flex-col gap-5 lg:sticky lg:top-6 lg:self-start">
              <div className="glass rounded-3xl p-5">
                <h2 className="text-[15px] font-bold text-ink">Candidater</h2>
                <button
                  onClick={() => setModalOpen(true)}
                  className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-semibold btn-primary"
                >
                  <FileText size={17} /> Générer CV et lettre
                </button>
                {offer.profil_conseille && NOMS_PROFIL[offer.profil_conseille] && (
                  <p className="mt-2 text-center text-[12.5px] text-ink-soft">
                    Profil utilisé : <strong className="text-ink">{NOMS_PROFIL[offer.profil_conseille]}</strong>
                  </p>
                )}
                <div className="mt-4"><BoutonPostuler offer={offer} /></div>
                <div className="mt-4 flex gap-2">
                  <button
                    onClick={() => basculer(offer.id)}
                    className="flex flex-1 items-center justify-center gap-2 rounded-xl border border-border px-3 py-2.5 text-[13px] font-semibold text-ink hover:bg-accent-soft"
                  >
                    <Bookmark size={15} className={estFavori(offer.id) ? "fill-accent text-accent" : ""} />
                    {estFavori(offer.id) ? "Enregistrée" : "Enregistrer"}
                  </button>
                  <button onClick={partager} className="flex flex-1 items-center justify-center gap-2 rounded-xl border border-border px-3 py-2.5 text-[13px] font-semibold text-ink hover:bg-accent-soft">
                    <Share2 size={15} /> {copie ? "Lien copié" : "Partager"}
                  </button>
                </div>
              </div>

              {infos.length > 0 && (
                <div className="glass rounded-3xl p-5">
                  <h2 className="text-[15px] font-bold text-ink">En bref</h2>
                  <dl className="mt-3 flex flex-col gap-3">
                    {infos.map(({ icon: Icon, label, value }) => (
                      <div key={label} className="flex items-start gap-3 text-[13.5px]">
                        <Icon size={16} className="mt-0.5 shrink-0 text-accent" />
                        <div><dt className="text-[12px] text-ink-soft">{label}</dt><dd className="font-semibold text-ink">{value}</dd></div>
                      </div>
                    ))}
                  </dl>
                </div>
              )}

              {contacts.length > 0 && (
                <div className="glass rounded-3xl p-5">
                  <h2 className="text-[15px] font-bold text-ink">Contact</h2>
                  <ul className="mt-3 flex flex-col gap-2.5 text-[13.5px] text-ink">
                    {contacts.map(({ icon: Icon, value }) => (
                      <li key={value} className="flex items-center gap-2.5 break-all"><Icon size={15} className="shrink-0 text-accent" /> {value}</li>
                    ))}
                  </ul>
                </div>
              )}
            </aside>
          </div>
        )}
      </main>

      {modalOpen && offer && <GenerateDocumentsModal offer={offer} onClose={() => setModalOpen(false)} />}
    </AppShell>
  );
}
