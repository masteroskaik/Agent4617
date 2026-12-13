"use client";

import { useEffect, useRef, useState } from "react";
import { KeyRound, Eye, EyeOff, AlertCircle, Loader2, Download, X } from "lucide-react";
import gsap from "gsap";
import { generateDocuments, downloadBlob, ApiError } from "@/lib/api";

export default function GenerateDocumentsModal({ offer, onClose }) {
  const overlayRef = useRef(null);
  const panelRef = useRef(null);
  const inputRef = useRef(null);

  const [password, setPassword] = useState("");
  const [obscure, setObscure] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    gsap.fromTo(overlayRef.current, { opacity: 0 }, { opacity: 1, duration: 0.2 });
    gsap.fromTo(
      panelRef.current,
      { opacity: 0, y: 16, scale: 0.97 },
      { opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(1.6)" }
    );
    inputRef.current?.focus();
  }, []);

  const close = () => {
    gsap.to(panelRef.current, { opacity: 0, y: 10, scale: 0.97, duration: 0.18 });
    gsap.to(overlayRef.current, { opacity: 0, duration: 0.18, onComplete: onClose });
  };

  const submit = async () => {
    if (!password.trim()) {
      setError("Le mot de passe est requis.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const blob = await generateDocuments(offer.id, password.trim());
      const slug = (offer.entreprise || "offre").toLowerCase().replace(/\s+/g, "-");
      downloadBlob(blob, `candidature-${slug}.zip`);
      close();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Une erreur inattendue s'est produite.");
      gsap.fromTo(panelRef.current, { x: -6 }, { x: 0, duration: 0.4, ease: "elastic.out(1, 0.4)" });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      ref={overlayRef}
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 p-4"
      onClick={(e) => e.target === overlayRef.current && close()}
    >
      <div ref={panelRef} className="w-full max-w-md rounded-3xl border border-border bg-[var(--surface-solid)] p-6 shadow-2xl">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent/10 text-accent">
              <KeyRound size={18} />
            </div>
            <h2 className="text-base font-bold text-ink">Générer les documents</h2>
          </div>
          <button onClick={close} className="text-gray-400 hover:text-ink" aria-label="Fermer">
            <X size={20} />
          </button>
        </div>

        <p className="mt-3 text-[13.5px] text-ink-soft">
          CV et lettre de motivation pour «&nbsp;{offer.titre || "ce poste"}&nbsp;».
        </p>

        <div className="relative mt-4">
          <KeyRound size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            ref={inputRef}
            type={obscure ? "password" : "text"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()}
            placeholder="Mot de passe"
            className="w-full rounded-lg border border-border bg-bg py-3 pl-9 pr-10 text-sm outline-none focus:border-accent"
          />
          <button
            onClick={() => setObscure((v) => !v)}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-ink"
          >
            {obscure ? <Eye size={16} /> : <EyeOff size={16} />}
          </button>
        </div>

        {error && (
          <div className="mt-3 flex items-center gap-2 text-[13px] text-danger">
            <AlertCircle size={15} />
            {error}
          </div>
        )}

        <div className="mt-6 flex justify-end gap-3">
          <button
            onClick={close}
            disabled={loading}
            className="rounded-lg px-4 py-2.5 text-sm font-semibold text-ink-soft hover:bg-bg"
          >
            Annuler
          </button>
          <button
            onClick={submit}
            disabled={loading}
            className="flex items-center gap-2 rounded-lg px-5 py-2.5 text-sm font-semibold disabled:opacity-70 btn-primary"
          >
            {loading ? <Loader2 size={16} className="animate-spin" /> : <Download size={16} />}
            {loading ? "Génération..." : "Générer"}
          </button>
        </div>
      </div>
    </div>
  );
}
