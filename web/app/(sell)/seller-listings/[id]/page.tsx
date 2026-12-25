import Listings from "../page";

export default async function Listing({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <Listings searchParams={Promise.resolve({ lot: id })} />;
}
