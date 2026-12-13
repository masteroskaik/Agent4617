import { redirect } from "next/navigation";

// Ancienne adresse : la page s'appelle maintenant « Importer une offre ».
export default function Page() {
  redirect("/importer");
}
