// Fail before starting a production web process, including on lazy upload settings.
import { webSettings } from "../web/lib/env.ts";
const web = webSettings();
if (!web.production || !web.uploadOrigin) throw new Error("Missing production upload origin");
console.log("Production web configuration passed");
