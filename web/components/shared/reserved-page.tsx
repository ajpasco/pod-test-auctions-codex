import { notFound } from "next/navigation";
import { features, type MenuFeature } from "../../lib/feature-availability";

export function reservedPage(feature?: MenuFeature) {
  return function ReservedPage() {
    if (!feature || !features[feature].enabled) notFound();
    return <main><h1>{features[feature].label}</h1></main>;
  };
}
