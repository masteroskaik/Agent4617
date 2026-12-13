"use client";

import { useRouter } from "next/navigation";
import useSWR from "swr";
import { Bookmark } from "lucide-react";
import AppShell from "@/components/AppShell";
import OfferCard from "@/components/OfferCard";
import PageHeader from "@/components/PageHeader";
import { fetchOffer } from "@/lib/api";
import { useFavoris } from "@/lib/favoris";

// Une offre retirée du serveur (404) est simplement omise de la liste.
async function charger(ids) {
  const resultats = await Promise.all(ids.map((id) => fetchOffer(id).catch(() => null)));
  return resultats.filter(Boolean);
}

export default function Enregistrees() {
  const router = useRouter();
  const { ids, estFavori, basculer } = useFavoris();
  const { data: offers, isLoading } = useSWR(ids.length ? ["favoris", ...ids] : null, () => charger(ids));

  return (
    <AppShell>
      <main className="mx-auto max-w-7xl px-4 pb-28 pt-6 sm:px-6 lg:pb-10">
        <PageHeader badge="Gardées dans ce navigateur" icon={Bookmark} titre="Offres" accent="enregistrées" />

        {ids.length === 0 && (
          <div className="flex flex-col items-center gap-3 py-20 text-center">
            <Bookmark size={44} className="text-ink-soft/50" />
            <p className="text-[15px] text-ink-soft">Aucune offre enregistrée pour le moment.</p>
            <button onClick={() => router.push("/")} className="rounded-xl px-5 py-2.5 text-sm font-semibold btn-primary">Voir les offres</button>
          </div>
        )}
        {isLoading && <div className="flex justify-center py-20"><div className="h-8 w-8 animate-spin rounded-full border-2 border-accent border-t-transparent" /></div>}
        {offers && offers.length > 0 && (
          <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
            {offers.map((offer) => (
              <OfferCard key={offer.id} offer={offer} onOpen={() => router.push(`/offres/${offer.id}`)} favori={estFavori(offer.id)} onFavori={() => basculer(offer.id)} />
            ))}
          </div>
        )}
      </main>
    </AppShell>
  );
}
