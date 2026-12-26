import { ApiError, getDeletionStatus } from "./api";

export async function memberDeletionStatus(
  member: string,
  options: Parameters<typeof getDeletionStatus>[0] = {},
) {
  const headers = new Headers(options.headers);
  headers.set("X-Expected-Member", member);
  const status = await getDeletionStatus({ ...options, headers });
  if (status.member_id !== member) throw new ApiError(403);
  return status;
}
