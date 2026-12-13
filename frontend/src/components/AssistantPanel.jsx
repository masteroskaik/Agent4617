"use client";

import { useEffect, useRef, useState } from "react";
import { Bot, Send, X, Lock, Sparkles } from "lucide-react";
import { askAssistant } from "@/lib/api";
import { useMotDePasse } from "@/lib/motdepasse";

const SUGGESTIONS = [
  "Quelles offres de stage DevOps sont disponibles ?",
  "Trouve-moi des offres en télétravail",
  "Les offres les plus adaptées à mon profil ?",
];
const SUGGESTIONS_OFFRE = ["Pourquoi cette offre me correspond ?", "Quels points vérifier avant de postuler ?"];

// offreId : si fourni, l'assistant parle de cette offre uniquement.
export default function AssistantPanel({ ouvert, onClose, offreId = null }) {
  const [password, setPassword] = useMotDePasse();
  const [saisie, setSaisie] = useState("");
  const [message, setMessage] = useState("");
  const [echanges, setEchanges] = useState([]);
  const [attente, setAttente] = useState(false);
  const [erreur, setErreur] = useState("");
  const fin = useRef(null);

  useEffect(() => {
    fin.current?.scrollIntoView({ behavior: "smooth" });
  }, [echanges, attente]);

  useEffect(() => {
    if (!ouvert) return;
    const echap = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", echap);
    return () => window.removeEventListener("keydown", echap);
  }, [ouvert, onClose]);

  if (!ouvert) return null;

  const envoyer = async (texte) => {
    const question = texte.trim();
    if (!question || attente) return;
    setErreur("");
    setMessage("");
    const historique = echanges.map((e) => ({ role: e.role, contenu: e.contenu }));
    setEchanges((e) => [...e, { role: "user", contenu: question }]);
    setAttente(true);
    try {
      const reponse = await askAssistant({ message: question, historique, offreId, password });
      setEchanges((e) => [...e, { role: "assistant", contenu: reponse }]);
    } catch (err) {
      setErreur(err.message);
      if (err.statusCode === 401) setPassword("");
      setEchanges((e) => e.slice(0, -1));
      setMessage(question);
    } finally {
      setAttente(false);
    }
  };

  return (
    <div className="fixed inset-0 z-30 flex items-end justify-end bg-navy/60 backdrop-blur-sm sm:p-6" onClick={onClose}>
      <section
        onClick={(e) => e.stopPropagation()}
        className="fade-up flex h-[88vh] w-full flex-col overflow-hidden rounded-t-3xl border border-border bg-[var(--surface-solid)] shadow-2xl sm:h-[640px] sm:max-w-md sm:rounded-3xl"
      >
        <header className="relative flex items-center gap-3 border-b border-border px-5 py-4">
          <div className="absolute inset-0 bg-gradient-to-r from-accent-soft to-transparent" />
          <div className="btn-primary relative flex h-10 w-10 items-center justify-center rounded-2xl"><Bot size={20} /></div>
          <div className="relative flex-1">
            <p className="text-[15px] font-extrabold text-ink">Assistant IA</p>
            <p className="text-[12px] text-ink-soft">{offreId ? "Parle de cette offre" : "Cherche dans les offres valables"}</p>
          </div>
          <button onClick={onClose} aria-label="Fermer" className="relative rounded-xl p-2 text-ink-soft hover:bg-accent-soft"><X size={18} /></button>
        </header>

        {!password ? (
          <form
            className="flex flex-1 flex-col items-center justify-center gap-4 px-8 text-center"
            onSubmit={(e) => { e.preventDefault(); setPassword(saisie.trim()); setSaisie(""); setErreur(""); }}
          >
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-soft text-accent"><Lock size={26} /></div>
            <p className="text-sm text-ink-soft">Entre le mot de passe pour utiliser l&apos;assistant. Il ne te sera demandé qu&apos;une fois par session.</p>
            <input
              type="password" value={saisie} onChange={(e) => setSaisie(e.target.value)} autoFocus placeholder="Mot de passe"
              className="w-full rounded-2xl border border-border bg-accent-soft px-4 py-3 text-sm text-ink outline-none focus:border-accent"
            />
            {erreur && <p className="text-[13px] text-danger">{erreur}</p>}
            <button className="btn-primary w-full rounded-2xl px-4 py-3 text-sm font-bold">Continuer</button>
          </form>
        ) : (
          <>
            <div className="flex-1 space-y-3 overflow-y-auto px-5 py-5">
              {echanges.length === 0 && (
                <div className="space-y-2.5">
                  <p className="flex items-center gap-2 text-sm font-semibold text-ink"><Sparkles size={15} className="text-accent" /> Pose une question, par exemple :</p>
                  {(offreId ? SUGGESTIONS_OFFRE : SUGGESTIONS).map((s) => (
                    <button key={s} onClick={() => envoyer(s)} className="btn-ghost block w-full rounded-2xl px-4 py-3 text-left text-[13.5px] text-ink">{s}</button>
                  ))}
                </div>
              )}
              {echanges.map((e, i) => (
                <div key={i} className={`fade-up flex ${e.role === "user" ? "justify-end" : "justify-start"}`}>
                  <p className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-[13.5px] leading-relaxed ${
                    e.role === "user" ? "btn-primary rounded-br-md" : "rounded-bl-md border border-border bg-accent-soft text-ink"
                  }`}>{e.contenu}</p>
                </div>
              ))}
              {attente && (
                <div className="dots inline-flex gap-1.5 rounded-2xl rounded-bl-md border border-border bg-accent-soft px-4 py-3.5">
                  <span className="h-2 w-2 rounded-full bg-accent" /><span className="h-2 w-2 rounded-full bg-accent" /><span className="h-2 w-2 rounded-full bg-accent" />
                </div>
              )}
              {erreur && <p className="text-[13px] text-danger">{erreur}</p>}
              <p className="pt-1 text-center text-[11.5px] text-ink-soft">L&apos;assistant peut se tromper : vérifie l&apos;annonce d&apos;origine avant de postuler.</p>
              <div ref={fin} />
            </div>
            <form className="flex gap-2 border-t border-border p-4" onSubmit={(e) => { e.preventDefault(); envoyer(message); }}>
              <input
                value={message} onChange={(e) => setMessage(e.target.value)} maxLength={2000} placeholder="Écris ta question…"
                className="flex-1 rounded-2xl border border-border bg-accent-soft px-4 py-3 text-sm text-ink outline-none placeholder:text-ink-soft focus:border-accent"
              />
              <button disabled={attente || !message.trim()} aria-label="Envoyer" className="btn-primary flex h-12 w-12 items-center justify-center rounded-2xl disabled:opacity-40"><Send size={18} /></button>
            </form>
          </>
        )}
      </section>
    </div>
  );
}
