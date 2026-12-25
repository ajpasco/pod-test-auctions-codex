import { redirect } from "next/navigation";

export default async function SavedReceipt({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  redirect("/verify/receipt?code=" + encodeURIComponent(code));
}
