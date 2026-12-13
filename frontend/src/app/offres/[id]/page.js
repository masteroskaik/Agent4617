import OfferDetail from "@/components/OfferDetail";

// Next.js 16 : params est une Promise, il faut l'attendre avant usage.
export default async function Page({ params }) {
  const { id } = await params;
  return <OfferDetail id={id} />;
}
