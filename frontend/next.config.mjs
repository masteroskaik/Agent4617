/** @type {import('next').NextConfig} */

// En-têtes de sécurité envoyés avec chaque page.
const entetes = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  // Empêche d'afficher le site dans la page d'un autre site (clickjacking).
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=()" },
  { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" },
];

const nextConfig = {
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: entetes }];
  },
};

export default nextConfig;
