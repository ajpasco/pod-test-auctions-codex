import { ResetForm, ResetUnavailable } from "../../../../components/account/reset-form";
import { ApiError, previewPasswordReset } from "../../../../lib/api";
import { webSettings } from "../../../../lib/env";

export default async function CompleteResetPage({ searchParams }: {
  searchParams: Promise<{ token?: string | string[] }>;
}) {
  const { token } = await searchParams;
  if (typeof token !== "string" || !token) return <ResetUnavailable />;
  try {
    await previewPasswordReset({ token }, { origin: webSettings().apiHost });
  } catch (error) {
    return <ResetUnavailable retry={!(error instanceof ApiError && error.status === 410)} />;
  }
  return <ResetForm token={token} />;
}
