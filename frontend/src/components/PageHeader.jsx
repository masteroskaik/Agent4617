// En-tête compact et commun aux pages (badge, titre avec dégradé, sous-titre facultatif).
export default function PageHeader({ badge, icon: Icon, titre, accent, sous }) {
  return (
    <header className="mb-6">
      {badge && (
        <span className="glass inline-flex items-center gap-2 rounded-full px-3 py-1 text-[12px] font-semibold text-ink-soft">
          {Icon && <Icon size={13} className="text-accent" />} {badge}
        </span>
      )}
      <h1 className="mt-3 text-3xl font-extrabold leading-tight tracking-tight text-ink sm:text-4xl">
        {titre} {accent && <span className="gradient-text">{accent}</span>}
      </h1>
      {sous && <p className="mt-2 max-w-xl text-[14.5px] leading-relaxed text-ink-soft">{sous}</p>}
    </header>
  );
}
