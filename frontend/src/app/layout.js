import "@fontsource-variable/plus-jakarta-sans";
import "./globals.css";

export const metadata = {
  title: "Agent 4617 — Veille emploi",
  description:
    "Agent 4617 — Veille automatisée d'offres emploi Data, IA et Cybersécurité.",
};

// Applique le thème enregistré avant l'affichage (évite un flash clair/sombre).
const SCRIPT_THEME = `try{document.documentElement.dataset.theme=localStorage.getItem("agent4617:theme")||"light"}catch(e){document.documentElement.dataset.theme="light"}`;

export const viewport = { themeColor: "#2f6bff" };

export default function RootLayout({ children }) {
  return (
    <html lang="fr" data-theme="light" suppressHydrationWarning className="h-full antialiased">
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_THEME }} />
      </head>
      <body className="min-h-full">{children}</body>
    </html>
  );
}
