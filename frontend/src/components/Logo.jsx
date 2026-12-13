import { useId } from "react";

// Logo d'Agent 4617 : un « 4 » avec un point de radar.
// Même dessin que le favicon (src/app/icon.svg) : à modifier aux deux endroits.
export default function Logo({ size = 44, className = "" }) {
  const id = useId();
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" className={className} role="img" aria-label="Agent 4617">
      <defs>
        <linearGradient id={`${id}g`} x1="6" y1="4" x2="58" y2="60" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#2f5bff" />
          <stop offset="0.55" stopColor="#3b8cff" />
          <stop offset="1" stopColor="#22d3ee" />
        </linearGradient>
        <radialGradient id={`${id}h`} cx="0.25" cy="0.12" r="0.8">
          <stop offset="0" stopColor="#fff" stopOpacity="0.45" />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
        </radialGradient>
      </defs>
      <rect width="64" height="64" rx="18" fill={`url(#${id}g)`} />
      <rect width="64" height="64" rx="18" fill={`url(#${id}h)`} />
      <path d="M39 13 14 41h35" fill="none" stroke="#fff" strokeWidth="6.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M39 13v38" fill="none" stroke="#fff" strokeWidth="6.5" strokeLinecap="round" />
      <circle cx="49.5" cy="15.5" r="5" fill="#a5f3fc" />
      <circle cx="49.5" cy="15.5" r="8" fill="none" stroke="#a5f3fc" strokeOpacity="0.55" strokeWidth="1.6" />
    </svg>
  );
}
