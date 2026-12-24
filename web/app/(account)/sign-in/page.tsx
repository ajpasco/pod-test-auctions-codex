import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { SignInForm } from "../../../components/account/sign-in-form";
import { readViewer, SESSION_COOKIE } from "../../../lib/session";

export default async function SignInPage({ searchParams }: { searchParams: Promise<{ continue?: string | string[] }> }) {
  const confirmationRecovery = (await searchParams).continue === "confirm";
  const viewer = await readViewer((await cookies()).get(SESSION_COOKIE)?.value);
  if (viewer.state === "member") redirect(confirmationRecovery && !viewer.member.confirmed ? "/confirm?reason=action" : "/browse");
  return <SignInForm suspendedSession={viewer.state === "suspended"} confirmationRecovery={confirmationRecovery} />;
}
