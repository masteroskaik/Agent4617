"use client";

import { useState } from "react";
import { FileUp, Loader2, Download, Send, Lock, CheckCircle2, AlertCircle } from "lucide-react";
import AppShell from "@/components/AppShell";
import { prepareApplication, downloadApplication, sendApplication, downloadBlob } from "@/lib/api";

const PROFILS = [
  ["", "Choisi automatiquement"],
  ["ia", "CV IA"],
  ["data", "CV Data"],
  ["mobile_web", "CV Mobile / Web"],
  ["devops_cyber", "CV DevOps / Cyber"],
];

const champ = "w-full rounded-xl border border-border bg-surface px-3.5 py-2.5 text-sm text-ink outline-none focus:border-accent";

function Champ({ label, children }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-[13px] font-semibold text-ink">{label}</span>
      {children}
    </label>
  );
}

export default function CandidatureManuelle() {
  const [form, setForm] = useState({ texte: "", titre: "", entreprise: "", destinataire: "", profil: "", password: "" });
  const [image, setImage] = useState(null);
  const [etat, setEtat] = useState("saisie"); // saisie | calcul | resultat
  const [resultat, setResultat] = useState(null);
  const [edition, setEdition] = useState({ destinataire: "", objet: "", corps: "" });
  const [erreur, setErreur] = useState("");
  const [info, setInfo] = useState("");
  const [action, setAction] = useState(false);

  const set = (cle) => (e) => setForm((f) => ({ ...f, [cle]: e.target.value }));
  const pret = form.password.trim() && (form.texte.trim() || image);

  const preparer = async (e) => {
    e.preventDefault();
    setErreur("");
    setInfo("");
    setEtat("calcul");
    try {
      const r = await prepareApplication({ ...form, image, password: form.password.trim() });
      setResultat(r);
      setEdition({ destinataire: r.destinataire || "", objet: r.objet || "", corps: r.corps || "" });
      setEtat("resultat");
    } catch (err) {
      setErreur(err.message);
      setEtat("saisie");
    }
  };

  const telecharger = async () => {
    setAction(true);
    setErreur("");
    try {
      downloadBlob(await downloadApplication(resultat.id, form.password.trim()), "candidature.zip");
    } catch (err) {
      setErreur(err.message);
    } finally {
      setAction(false);
    }
  };

  const envoyer = async () => {
    setAction(true);
    setErreur("");
    setInfo("");
    try {
      await sendApplication(resultat.id, edition, form.password.trim());
      setInfo(`Candidature envoyée à ${edition.destinataire}.`);
    } catch (err) {
      setErreur(err.message);
    } finally {
      setAction(false);
    }
  };

  return (
    <AppShell>
      <main className="mx-auto max-w-4xl px-4 pb-28 pt-6 sm:px-6 lg:pb-10">
        <h1 className="text-2xl font-bold text-ink sm:text-3xl">Candidature manuelle</h1>
        <p className="mt-1 text-sm text-ink-soft">Colle une annonce (texte ou capture d&apos;écran) : l&apos;agent prépare le CV, la lettre et le message.</p>

        {etat !== "resultat" && (
          <form onSubmit={preparer} className="mt-6 flex flex-col gap-4 rounded-2xl border border-border bg-surface p-5">
            <Champ label="Texte de l'annonce">
              <textarea value={form.texte} onChange={set("texte")} rows={8} maxLength={20000} placeholder="Colle ici le texte de l'annonce…" className={champ} />
            </Champ>

            <label className="flex cursor-pointer items-center gap-3 rounded-xl border border-dashed border-border px-4 py-3 text-sm text-ink-soft hover:bg-accent-soft">
              <FileUp size={20} className="text-accent" />
              <span className="flex-1">{image ? image.name : "Ou ajoute une capture de l'annonce (image, 10 Mo maximum)"}</span>
              <input type="file" accept="image/*" className="hidden" onChange={(e) => setImage(e.target.files?.[0] || null)} />
              {image && <button type="button" onClick={(e) => { e.preventDefault(); setImage(null); }} className="text-[12px] font-semibold text-danger">Retirer</button>}
            </label>

            <div className="grid gap-4 sm:grid-cols-2">
              <Champ label="Titre du poste (facultatif)"><input value={form.titre} onChange={set("titre")} className={champ} /></Champ>
              <Champ label="Entreprise (facultatif)"><input value={form.entreprise} onChange={set("entreprise")} className={champ} /></Champ>
              <Champ label="E-mail du destinataire (facultatif)"><input type="email" value={form.destinataire} onChange={set("destinataire")} className={champ} /></Champ>
              <Champ label="Profil de CV">
                <select value={form.profil} onChange={set("profil")} className={champ}>
                  {PROFILS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
              </Champ>
            </div>

            <Champ label="Mot de passe">
              <div className="relative">
                <Lock size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-soft" />
                <input type="password" value={form.password} onChange={set("password")} className={`${champ} pl-9`} />
              </div>
            </Champ>

            {erreur && <p className="flex items-center gap-2 text-[13px] text-danger"><AlertCircle size={15} /> {erreur}</p>}

            <button disabled={!pret || etat === "calcul"} className="flex items-center justify-center gap-2 rounded-xl bg-accent px-5 py-3 text-sm font-semibold text-white hover:bg-accent-dark disabled:opacity-50">
              {etat === "calcul" ? <><Loader2 size={17} className="animate-spin" /> Préparation en cours (jusqu&apos;à une minute)…</> : "Préparer la candidature"}
            </button>
          </form>
        )}

        {etat === "resultat" && resultat && (
          <div className="mt-6 flex flex-col gap-5">
            <div className="rounded-2xl border border-border bg-surface p-5">
              <p className="flex items-center gap-2 text-[15px] font-bold text-ink"><CheckCircle2 size={18} className="text-success" /> Candidature prête</p>
              <p className="mt-2 text-[13.5px] text-ink-soft">
                {resultat.analyse?.titre && <>Poste : <strong className="text-ink">{resultat.analyse.titre}</strong>. </>}
                {resultat.analyse?.entreprise && <>Entreprise : <strong className="text-ink">{resultat.analyse.entreprise}</strong>. </>}
                Profil utilisé : <strong className="text-ink">{resultat.profil?.nom}</strong>.
              </p>
              {resultat.projets?.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {resultat.projets.map((p) => <span key={String(p)} className="rounded-full bg-accent-soft px-3 py-1 text-[12.5px] font-semibold text-accent-dark">{typeof p === "string" ? p : p.nom || p.titre}</span>)}
                </div>
              )}
              <button onClick={telecharger} disabled={action} className="mt-4 flex items-center gap-2 rounded-xl bg-accent px-5 py-2.5 text-sm font-semibold text-white hover:bg-accent-dark disabled:opacity-50">
                <Download size={16} /> Télécharger le ZIP (CV, lettre, message, .eml)
              </button>
            </div>

            <div className="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-5">
              <p className="text-[15px] font-bold text-ink">Message de candidature</p>
              <Champ label="Destinataire"><input type="email" value={edition.destinataire} onChange={(e) => setEdition((x) => ({ ...x, destinataire: e.target.value }))} className={champ} /></Champ>
              <Champ label="Objet"><input value={edition.objet} onChange={(e) => setEdition((x) => ({ ...x, objet: e.target.value }))} className={champ} /></Champ>
              <Champ label="Message"><textarea rows={10} value={edition.corps} onChange={(e) => setEdition((x) => ({ ...x, corps: e.target.value }))} className={champ} /></Champ>

              {resultat.envoi_direct_disponible ? (
                <button onClick={envoyer} disabled={action || !edition.destinataire} className="flex items-center justify-center gap-2 rounded-xl border border-accent px-5 py-2.5 text-sm font-semibold text-accent hover:bg-accent-soft disabled:opacity-50">
                  <Send size={16} /> Envoyer par e-mail
                </button>
              ) : (
                <p className="rounded-xl bg-bg px-4 py-3 text-[12.5px] text-ink-soft">L&apos;envoi direct n&apos;est pas configuré : télécharge le ZIP et ouvre le fichier candidature.eml.</p>
              )}
              {info && <p className="flex items-center gap-2 text-[13px] font-semibold text-success"><CheckCircle2 size={15} /> {info}</p>}
              {erreur && <p className="flex items-center gap-2 text-[13px] text-danger"><AlertCircle size={15} /> {erreur}</p>}
            </div>

            <button onClick={() => { setEtat("saisie"); setResultat(null); setInfo(""); setErreur(""); }} className="self-start text-sm font-semibold text-accent-dark hover:underline">
              Préparer une autre candidature
            </button>
          </div>
        )}
      </main>
    </AppShell>
  );
}
