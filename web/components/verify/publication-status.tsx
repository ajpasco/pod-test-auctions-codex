"use client";

import { useEffect, useRef, useState } from "react";
import { getPublication, type Publication, type PublicEvidence } from "../../lib/api";

export function useIndependentCopy(id: string | undefined, cancelled: boolean) {
  const [copy, setCopy] = useState<Publication>();
  useEffect(() => {
    if (!id) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const check = async () => {
      const result = await getPublication(id, { signal: controller.signal })
        .catch(() => ({ status: "unavailable", url: null }));
      if (controller.signal.aborted) return;
      setCopy(result);
      if (result.status === "pending") timer = setTimeout(check, 5000);
    };
    void check();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [id]);

  const url = copy?.url;
  const published = copy?.status === "published" && url &&
    (url.startsWith("https://github.com/") || url.startsWith("/verify/lots/" + id + "/published/"));
  const link = published && (
    <a className={cancelled ? "action primary" : "action"} href={url}>View published copy</a>
  );
  const notice = id && (
    <div className="publication" role="status">
      {!copy ? "Checking publication…" :
        published ? "Independent copy · Published" :
        <span className="notice">{copy.status === "pending" ?
          "Independent copy pending publication." : "Independent copy · Unavailable. Try again later."}</span>}
    </div>
  );
  return { notice, action: link, pending: copy?.status === "pending" };
}

export function PublishedDownload({ log }: { log: PublicEvidence }) {
  const link = useRef<HTMLAnchorElement>(null);
  useEffect(() => {
    const file = URL.createObjectURL(new Blob([JSON.stringify(log, null, 2)], { type: "application/json" }));
    if (link.current) link.current.href = file;
    return () => URL.revokeObjectURL(file);
  }, [log]);
  return <a ref={link} className={log.status === "cancelled" ? "action primary" : "action"} download={"published-" + log.auction_id + ".json"}>
    Download JSON
  </a>;
}
