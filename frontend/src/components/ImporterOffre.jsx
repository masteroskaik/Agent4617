"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { mutate } from "swr";
import { ImagePlus, Loader2, Lock, X, CheckCircle2, AlertCircle, Copy, Wand2, ArrowRight, RotateCcw } from "lucide-react";
import AppShell from "@/components/AppShell";
import OfferCard from "@/components/OfferCard";
import PageHeader from "@/components/PageHeader";
import { importOffer } from "@/lib/api";
import { useMotDePasse } from "@/lib/motdepasse";

const ETAPES = ["Lecture de l'annonce", "Extraction : titre, lieu, missions, contact…", "Calcul de l'adéquation avec ton profil"];

export default function ImporterOffre() {
  const router = useRouter();
  const [password, setPassword] = useMotDePasse();
  const [saisieMdp, setSaisieMdp] = useState("");
  const [texte, setTexte] = useState("");
  const [image, setImage] = useState(null);
  const [apercu, setApercu] = useState("");
  const [survol, setSurvol] = useState(false);
  const [etat, setEtat] = useState("saisie"); // saisie | analyse | resultat
  const [etape, setEtape] = useState(0);
  const [resultat, setResultat] = useState(null);
  const [erreur, setErreur] = useState("");
  const fichier = useRef(null);

  const choisirImage = (f) => {
    if (!f || !f.type.startsWith("image/")) return;
    setImage(f);
    setApercu((ancien) => {
      if (ancien) URL.revokeObjectURL(ancien);
      return URL.createObjectURL(f);
    });
  };
  const retirerImage = () => {
    setImage(null);
    setApercu((ancien) => {
      if (ancien) URL.revokeObjectURL(ancien);
      return "";
    });
  };

  // Ctrl+V n'importe où : une image collée devient la capture, du texte remplit l'annonce.
  useEffect(() => {
    if (etat !== "saisie") return;
    const colle = (e) => {
      const img = [...(e.clipboardData?.files || [])].find((f) => f.type.startsWith("image/"));
      if (img) {
        e.preventDefault();
        choisirImage(img);
        return;
      }
      const cible = document.activeElement?.tagName;
      const t = e.clipboardData?.getData("text");
      if (t && cible !== "TEXTAREA" && cible !== "INPUT") {
        e.preventDefault();
        setTexte((x) => (x ? `${x}\n${t}` : t));
      }
    };
    window.addEventListener("paste", colle);
    return () => window.removeEventListener("paste", colle);
  }, [etat]);

  // Fait défiler les étapes pendant l'analyse.
  useEffect(() => {
    if (etat !== "analyse") return;
    const t = setInterval(() => setEtape((n) => Math.min(n + 1, ETAPES.length - 1)), 2200);
    return () => clearInterval(t);
  }, [etat]);

  const pret = (texte.trim() || image) && password;

  const lancer = async () => {
    setErreur("");
    setEtape(0);
    setEtat("analyse");
    try {
      const r = await importOffer({ texte: texte.trim(), image, password });
      setResultat(r);
      setEtat("resultat");
      // Rafraîchit la liste des offres et les chiffres du bandeau.
      mutate((k) => typeof k === "string" && (k.startsWith("$inf$") || k === "stats"));
    } catch (err) {
      if (err.statusCode === 401) setPassword("");
      setErreur(err.message);
      setEtat("saisie");
    }
  };

  const recommencer = () => {
    setTexte("");
    retirerImage();
    setResultat(null);
    setErreur("");
    setEtat("saisie");
  };

  return (
    <AppShell>
      <main className="mx-auto max-w-3xl px-4 pb-32 pt-8 sm:px-8 lg:pb-12">
        <PageHeader badge="Analyse automatique par IA" icon={Wand2} titre="Importe une offre," accent="l'IA fait le reste." />

        {etat === "saisie" && (
          <div className="fade-up flex flex-col gap-4">
            <div className="glass rounded-3xl p-2 transition-shadow focus-within:shadow-[0_0_0_3px_rgb(var(--glow)/0.3)]">
              <textarea
                value={texte} onChange={(e) => setTexte(e.target.value)} rows={9} maxLength={20000}
                placeholder="Colle ici le texte de l'annonce (Ctrl+V)…"
                className="w-full resize-y rounded-2xl bg-transparent p-4 text-[14.5px] leading-relaxed text-ink outline-none placeholder:text-ink-soft"
              />
            </div>

            <div
              onDragOver={(e) => { e.preventDefault(); setSurvol(true); }}
              onDragLeave={() => setSurvol(false)}
              onDrop={(e) => { e.preventDefault(); setSurvol(false); choisirImage(e.dataTransfer.files?.[0]); }}
              onClick={() => !image && fichier.current?.click()}
              className={`glass relative flex cursor-pointer items-center gap-4 rounded-3xl border-dashed p-5 transition-all ${survol ? "scale-[1.01] border-accent bg-accent-soft" : "hover:bg-accent-soft"}`}
            >
              <input ref={fichier} type="file" accept="image/*" className="hidden" onChange={(e) => choisirImage(e.target.files?.[0])} />
              {apercu ? (
                <>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={apercu} alt="Aperçu de la capture" className="h-20 w-20 rounded-2xl object-cover" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold text-ink">{image.name}</p>
                    <p className="text-[12.5px] text-ink-soft">{(image.size / 1024).toFixed(0)} Ko · le texte sera lu automatiquement (OCR)</p>
                  </div>
                  <button onClick={(e) => { e.stopPropagation(); retirerImage(); }} aria-label="Retirer l'image" className="rounded-xl p-2 text-ink-soft hover:bg-accent-soft"><X size={18} /></button>
                </>
              ) : (
                <>
                  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent"><ImagePlus size={26} /></div>
                  <div>
                    <p className="text-sm font-bold text-ink">Ajoute une capture de l&apos;annonce</p>
                    <p className="text-[12.5px] text-ink-soft">Glisse-la ici, clique pour choisir, ou colle-la avec Ctrl+V (10 Mo max)</p>
                  </div>
                </>
              )}
            </div>

            {!password && (
              <form className="glass flex items-center gap-3 rounded-3xl p-3 pl-5" onSubmit={(e) => { e.preventDefault(); setPassword(saisieMdp.trim()); setSaisieMdp(""); }}>
                <Lock size={17} className="text-accent" />
                <input type="password" value={saisieMdp} onChange={(e) => setSaisieMdp(e.target.value)} placeholder="Mot de passe du serveur" className="flex-1 bg-transparent text-sm text-ink outline-none placeholder:text-ink-soft" />
                <button className="btn-ghost rounded-2xl px-4 py-2 text-[13px] font-bold">Valider</button>
              </form>
            )}

            {erreur && <p className="flex items-center gap-2 text-[13.5px] text-danger"><AlertCircle size={16} /> {erreur}</p>}

            <button onClick={lancer} disabled={!pret} className="btn-primary flex items-center justify-center gap-2 rounded-2xl px-6 py-4 text-[15px] font-bold disabled:cursor-not-allowed disabled:opacity-40">
              <Wand2 size={18} /> Analyser et ajouter l&apos;offre
            </button>
          </div>
        )}

        {etat === "analyse" && (
          <div className="glass fade-up rounded-3xl p-8">
            <div className="flex items-center gap-3 text-ink"><Loader2 size={22} className="animate-spin text-accent" /><p className="text-lg font-extrabold">Analyse en cours…</p></div>
            <ul className="mt-6 space-y-3.5">
              {ETAPES.map((e, i) => (
                <li key={e} className={`flex items-center gap-3 text-[14.5px] transition-opacity ${i <= etape ? "opacity-100" : "opacity-35"}`}>
                  {i < etape ? <CheckCircle2 size={18} className="text-success" /> : i === etape ? <Loader2 size={18} className="animate-spin text-accent" /> : <span className="h-[18px] w-[18px] rounded-full border border-border" />}
                  <span className="text-ink">{e}</span>
                </li>
              ))}
            </ul>
            <p className="mt-6 text-[12.5px] text-ink-soft">Cela peut prendre jusqu&apos;à une minute pour une image.</p>
          </div>
        )}

        {etat === "resultat" && resultat && (
          <div className="fade-up flex flex-col gap-5">
            {resultat.statut === "pertinent" && resultat.offre ? (
              <>
                <p className="flex items-center gap-2 text-lg font-extrabold text-ink"><CheckCircle2 className="text-success" /> Offre ajoutée à ta liste</p>
                <OfferCard offer={resultat.offre} onOpen={() => router.push(`/offres/${resultat.offre.id}`)} />
                <button onClick={() => router.push(`/offres/${resultat.offre.id}`)} className="btn-primary flex items-center justify-center gap-2 rounded-2xl px-6 py-3.5 text-[15px] font-bold">
                  Ouvrir l&apos;offre et générer CV + lettre <ArrowRight size={17} />
                </button>
              </>
            ) : resultat.statut === "doublon" ? (
              <div className="glass rounded-3xl p-6">
                <p className="flex items-center gap-2 text-lg font-extrabold text-ink"><Copy size={20} className="text-accent" /> Cette annonce existe déjà</p>
                <p className="mt-2 text-sm text-ink-soft">Elle a déjà été importée ou collectée : retrouve-la avec la recherche sur la page des offres.</p>
              </div>
            ) : (
              <div className="glass rounded-3xl p-6">
                <p className="flex items-center gap-2 text-lg font-extrabold text-ink"><AlertCircle size={20} className="text-amber-400" /> Annonce écartée</p>
                <p className="mt-2 text-sm text-ink-soft">Elle ne correspond pas aux domaines suivis (Data, IA, DevOps, Cybersécurité), ou le texte était trop court pour être analysé. Vérifie que tout le texte de l&apos;annonce est bien collé.</p>
              </div>
            )}
            <button onClick={recommencer} className="btn-ghost flex items-center justify-center gap-2 self-start rounded-2xl px-5 py-2.5 text-sm font-bold text-ink"><RotateCcw size={15} /> Importer une autre offre</button>
          </div>
        )}
      </main>
    </AppShell>
  );
}
