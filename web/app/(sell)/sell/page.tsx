import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { reservedPage } from "../../../components/shared/reserved-page";
import { readViewer, SESSION_COOKIE } from "../../../lib/session";

const ReservedSell = reservedPage("sell");

export default async function SellPage() {
  const viewer = await readViewer((await cookies()).get(SESSION_COOKIE)?.value);
  if (viewer.state === "member" && !viewer.member.confirmed) {
    redirect("/confirm?reason=action");
  }
  return <ReservedSell />;
}
