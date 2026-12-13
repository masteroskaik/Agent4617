"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import useSWRInfinite from "swr/infinite";
import { Inbox, WifiOff, Sparkles } from "lucide-react";
import gsap from "gsap";
import { fetchOffers } from "@/lib/api";
import OfferCard from "@/components/OfferCard";
import SkeletonCard from "@/components/SkeletonCard";
import FilterBar from "@/components/FilterBar";
import StatsBanner from "@/components/StatsBanner";
import AppShell from "@/components/AppShell";
import { useFavoris } from "@/lib/favoris";

const PAGE = 12;
const FILTRES_INITIAUX = { q: "", categorie: "", source: "", contrat: "", workMode: "", scoreMin: 0, tri: "recent" };

export default function Dashboard() {
  const router = useRouter();
  const [filtres, setFiltres] = useState(FILTRES_INITIAUX);
  const [recherche, setRecherche] = useState("");
  const { estFavori, basculer } = useFavoris();
  const listRef = useRef(null);

  // La recherche par mot attend 400 ms après la dernière frappe.
  useEffect(() => {
    const t = setTimeout(() => setRecherche(filtres.q), 400);
    return () => clearTimeout(t);
  }, [filtres.q]);

  const actifs = { ...filtres, q: recherche };
  const { data, error, isLoading, isValidating, size, setSize, mutate } = useSWRInfinite(
    (index, precedent) => (precedent && precedent.offers.length < PAGE ? null : ["offers", index, actifs]),
    ([, index, f]) => fetchOffers({ ...f, skip: index * PAGE, limit: PAGE }),
    { revalidateFirstPage: false }
  );

  const offers = data ? data.flatMap((p) => p.offers) : [];
  const total = data?.[0]?.total ?? 0;
  const resteAcharger = offers.length < total;

  // Entrée en cascade quand la liste change (pas à chaque « Charger plus »).
  useEffect(() => {
    if (offers.length > 0 && listRef.current) {
      gsap.fromTo(
        listRef.current.children,
        { opacity: 0, y: 26, scale: 0.97 },
        { opacity: 1, y: 0, scale: 1, duration: 0.55, stagger: 0.05, ease: "power3.out", overwrite: true, clearProps: "opacity,scale" }
      );
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [recherche, filtres.categorie, filtres.source, filtres.contrat, filtres.workMode, filtres.scoreMin, filtres.tri, isLoading]);

  return (
    <AppShell>
      <main className="mx-auto max-w-7xl px-4 pb-40 pt-6 sm:px-8 lg:pb-12">
        <section className="border-gradient relative mb-5 overflow-hidden rounded-3xl p-5 sm:p-6">
          <div className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-accent/20 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 left-1/3 h-48 w-48 rounded-full bg-cyan-400/15 blur-3xl" />
          <div className="relative flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <span className="inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-[12px] font-semibold text-ink-soft">
                <Sparkles size={13} className="text-accent" /> Veille automatique · Data, IA, DevOps, Cyber
              </span>
              <h1 className="mt-3 text-2xl font-extrabold leading-tight tracking-tight text-ink sm:text-[2.1rem]">
                Ton prochain poste, <span className="gradient-text">trouvé pour toi.</span>
              </h1>
            </div>
            <StatsBanner />
          </div>
        </section>

        {/* La barre (recherche + catégories) reste collée en haut pendant le défilement */}
        <FilterBar filtres={filtres} onChange={setFiltres} onReset={() => setFiltres(FILTRES_INITIAUX)} />

        <p className="mb-4 mt-6 text-[13px] font-semibold uppercase tracking-wider text-ink-soft">
          {data ? `${total} offre${total > 1 ? "s" : ""}` : "Chargement…"}
        </p>

        {isLoading && (
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
            {[0, 1, 2, 3, 4, 5].map((i) => <SkeletonCard key={i} />)}
          </div>
        )}

        {error && !data && (
          <div className="glass flex flex-col items-center gap-4 rounded-3xl py-20 text-center">
            <WifiOff size={44} className="text-danger" />
            <p className="text-[15px] text-ink-soft">Impossible de contacter le serveur.</p>
            <button onClick={() => mutate()} className="btn-primary rounded-2xl px-6 py-2.5 text-sm font-bold">Réessayer</button>
          </div>
        )}

        {data && offers.length === 0 && (
          <div className="glass flex flex-col items-center gap-4 rounded-3xl py-20 text-center">
            <Inbox size={44} className="text-ink-soft/60" />
            <p className="text-[15px] text-ink-soft">Aucune offre ne correspond à ces filtres.</p>
            <button onClick={() => setFiltres(FILTRES_INITIAUX)} className="btn-ghost rounded-2xl px-6 py-2.5 text-sm font-bold">Réinitialiser les filtres</button>
          </div>
        )}

        {offers.length > 0 && (
          <div ref={listRef} className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
            {offers.map((offer) => (
              <OfferCard
                key={offer.id} offer={offer} onOpen={() => router.push(`/offres/${offer.id}`)}
                favori={estFavori(offer.id)} onFavori={() => basculer(offer.id)}
              />
            ))}
          </div>
        )}

        {resteAcharger && (
          <div className="mt-10 flex justify-center">
            <button onClick={() => setSize(size + 1)} disabled={isValidating} className="btn-ghost rounded-2xl px-9 py-3 text-sm font-bold text-ink disabled:opacity-50">
              {isValidating ? "Chargement…" : `Charger plus (${total - offers.length} restantes)`}
            </button>
          </div>
        )}
      </main>
    </AppShell>
  );
}
