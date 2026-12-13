import { useId } from "react";

export default function ScoreRing({ score, size = 58 }) {
  const id = useId();
  if (score == null) return null;
  const r = 22;
  const c = +(2 * Math.PI * r).toFixed(2);
  const [a, b] =
    score >= 70 ? ["#34d399", "#22d3ee"] : score >= 40 ? ["#5b8cff", "#22d3ee"] : ["#fbbf24", "#fb923c"];
  return (
    <div className="flex flex-col items-center" title="Adéquation avec ton profil">
      <svg width={size} height={size} viewBox="0 0 56 56" role="img" aria-label={`Adéquation ${score}%`}>
        <defs>
          <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor={a} />
            <stop offset="100%" stopColor={b} />
          </linearGradient>
        </defs>
        <circle cx="28" cy="28" r={r} fill="none" stroke="var(--border)" strokeWidth="5" />
        <circle
          className="ring"
          cx="28" cy="28" r={r} fill="none" stroke={`url(#${id})`} strokeWidth="5" strokeLinecap="round"
          style={{ "--c": c, "--to": +(c * (1 - score / 100)).toFixed(2) }}
          transform="rotate(-90 28 28)"
        />
        <text x="28" y="33" textAnchor="middle" fontSize="14" fontWeight="800" fill="var(--ink)">
          {score}%
        </text>
      </svg>
      <span className="mt-0.5 text-[10.5px] font-medium uppercase tracking-wider text-ink-soft">Adéquation</span>
    </div>
  );
}
