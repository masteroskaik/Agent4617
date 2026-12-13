export default function SkeletonCard() {
  return (
    <div className="glass rounded-3xl p-5">
      <div className="flex items-center gap-3">
        <div className="shimmer h-12 w-12 rounded-2xl" />
        <div className="flex-1 space-y-2"><div className="shimmer h-3.5 w-2/3 rounded-full" /><div className="shimmer h-3 w-1/3 rounded-full" /></div>
        <div className="shimmer h-12 w-12 rounded-full" />
      </div>
      <div className="shimmer mt-5 h-5 w-4/5 rounded-full" />
      <div className="mt-4 flex gap-2"><div className="shimmer h-6 w-20 rounded-full" /><div className="shimmer h-6 w-16 rounded-full" /></div>
      <div className="shimmer mt-4 h-3 w-full rounded-full" />
      <div className="shimmer mt-2 h-3 w-3/4 rounded-full" />
      <div className="shimmer mt-5 h-16 w-full rounded-2xl" />
      <div className="mt-5 grid grid-cols-2 gap-2"><div className="shimmer h-10 rounded-2xl" /><div className="shimmer h-10 rounded-2xl" /></div>
    </div>
  );
}
