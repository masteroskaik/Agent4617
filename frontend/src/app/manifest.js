export default function manifest() {
  return {
    name: "Agent 4617",
    short_name: "Agent 4617",
    description: "Veille automatisée d'offres emploi Data, IA, DevOps et Cybersécurité.",
    start_url: "/",
    display: "standalone",
    background_color: "#f2f5ff",
    theme_color: "#2f6bff",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
