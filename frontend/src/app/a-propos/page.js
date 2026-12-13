import AppShell from "@/components/AppShell";
import Logo from "@/components/Logo";
import { Radar, FileText, Bot, Lock, FilePlus2 } from "lucide-react";

export const metadata = { title: "À propos — Agent 4617" };

const POINTS = [
  { icon: Radar, titre: "Veille automatique", texte: "Les offres Data, IA, DevOps et Cybersécurité sont collectées depuis Telegram et France Travail, puis triées par adéquation avec ton profil." },
  { icon: FilePlus2, titre: "Import d'offres", texte: "Colle le texte ou une capture d'une annonce trouvée ailleurs : l'IA en extrait les informations et l'ajoute à ta liste." },
  { icon: FileText, titre: "CV et lettre sur mesure", texte: "Pour chaque offre, l'agent choisit le profil de CV le plus adapté et prépare un CV, une lettre et un message de candidature." },
  { icon: Bot, titre: "Assistant IA", texte: "Pose une question sur une offre ou demande de retrouver des offres. L'assistant peut se tromper : vérifie toujours l'annonce d'origine." },
  { icon: Lock, titre: "Protégé par mot de passe", texte: "La génération de documents, l'import d'offres et l'assistant demandent le mot de passe du serveur. Les documents générés sont supprimés après quelques heures." },
];

export default function Page() {
  return (
    <AppShell>
      <main className="mx-auto max-w-4xl px-4 pb-28 pt-6 sm:px-6 lg:pb-10">
        <div className="border-gradient flex items-center gap-4 rounded-3xl p-6">
          <Logo size={64} className="drop-shadow-[0_8px_18px_rgb(var(--glow)/0.45)]" />
          <div>
            <h1 className="text-3xl font-extrabold tracking-tight text-ink sm:text-4xl">Agent <span className="gradient-text">4617</span></h1>
            <p className="mt-1 text-sm text-ink-soft">Ton allié carrière : il trouve les offres, évalue leur adéquation et prépare tes candidatures.</p>
          </div>
        </div>
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          {POINTS.map(({ icon: Icon, titre, texte }) => (
            <div key={titre} className="glass rounded-3xl p-5">
              <Icon size={22} className="text-accent" />
              <h2 className="mt-2 text-[15px] font-bold text-ink">{titre}</h2>
              <p className="mt-1 text-[13.5px] leading-relaxed text-ink-soft">{texte}</p>
            </div>
          ))}
        </div>
        <p className="mt-6 text-center text-[12.5px] text-ink-soft">Développé par M&apos;ôskaik Studio</p>
      </main>
    </AppShell>
  );
}
