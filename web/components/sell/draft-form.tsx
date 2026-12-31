"use client";
import { useEffect, useState, useRef, type FormEvent } from "react";
import {
  ApiError,
  createDraft,
  updateDraft,
  getSessionCsrf,
  previewDraft,
  publishListing,
  uploadPhoto,
  type Draft,
  type Published,
} from "../../lib/api";
import { Preview, Confirmation, type Review } from "./preview";
import styles from "./form.module.css";

const failure = "That didn’t go through. Try again.";
const pause = () => new Promise((resolve) => setTimeout(resolve, 300));

function photoType(file: File) {
  const ext = file.name.split(".").pop()?.toLowerCase();
  const type = ext === "jpg" ? "image/jpeg" : "image/" + ext;
  return file.type && file.type !== type ? "" : type;
}

function placePreview(submit: HTMLDivElement | null) {
  if (!submit) return;
  const form = submit.closest("form")!;
  const fields = form.querySelector("fieldset")!;
  const phone = window.matchMedia("(max-width: 740px)");

  // Prefer Preview at the end. On short phones, use space before the
  // timing group for early access, keeping multiple corrections together.
  const layout = () => {
    if (!phone.matches) return;
    const rows = Array.from(fields.querySelectorAll<HTMLElement>("label, p"));
    const timing = rows.findIndex(row => row.querySelector('[name="duration"]'));
    const slot = submit.offsetHeight + parseFloat(getComputedStyle(form).rowGap);
    // Measure where each field would end without an earlier Preview row.
    const ends = rows.map(row => row.getBoundingClientRect().bottom -
      (row.hasAttribute("data-after-preview") ? slot : 0));
    const short = ends[timing] + window.scrollY > window.innerHeight;
    const multipleErrors = fields.querySelectorAll('[aria-invalid="true"]').length > 1;
    const firstOverflow = ends.findIndex(end => end + slot > window.innerHeight);
    const early = short && !multipleErrors && firstOverflow > 0;
    const split = Math.min(firstOverflow, timing);
    rows.forEach((row, index) =>
      row.toggleAttribute("data-after-preview", early && index >= split));
  };
  layout();
  const observer = new ResizeObserver(layout);
  observer.observe(form);
  window.addEventListener("scroll", layout);
  window.addEventListener("resize", layout);
  return () => {
    observer.disconnect();
    window.removeEventListener("scroll", layout);
    window.removeEventListener("resize", layout);
  };
}

export function DraftForm({ member }: { member: string }) {
  // Keep the opening identity for as long as this form retains input.
  const [openingMember] = useState(member);
  const [accountChanged, setAccountChanged] = useState(false);
  const id = useRef<string | null>(null);
  const retained = useRef<string[]>([]);
  const [remote, setRemote] = useState<Draft["photos"]>([]);
  const [files, setFiles] = useState<File[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [review, setReview] = useState<Review>();
  const [published, setPublished] = useState<Published>();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState("");
  const [scheduled, setScheduled] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const fieldsRef = useRef<HTMLDivElement>(null);
  const hasFieldErrors = Object.keys(errors).some((key) => key !== "general");
  const photoNote = files.length || remote?.length ? "photo-note" : undefined;

  useEffect(() => {
    const fields = fieldsRef.current;
    if (pending || !fields) return;
    const invalid = fields.querySelector<HTMLElement>(
      '[aria-invalid="true"]',
    );
    invalid?.focus({ preventScroll: true });
  }, [pending]);

  function feedback(key: string) {
    const problem = errors[key];
    const note = key === "photos" ? photoNote : undefined;
    return {
      "aria-invalid": problem ? true : undefined,
      "aria-describedby": problem ? "error-" + key : note,
    };
  }

  function edit() {
    setReview(undefined);
    window.scrollTo(0, 0);
  }
  function error(key: string) {
    return (
      errors[key] && (
        <span id={"error-" + key} className="error" role="alert">
          {errors[key]}
        </span>
      )
    );
  }
  async function showPreview(
    listing: string,
    headers: HeadersInit,
    expected: string,
  ) {
    const signal = AbortSignal.timeout(10000);
    for (;;) {
      const result = await previewDraft(listing, { headers, signal });
      if (!result.images.length) {
        await pause();
        continue;
      }
      const { draft, revision, images, price_cents: price } = result;
      retained.current = result.photo_ids;
      if (expected !== revision) {
        const timed = draft.start !== "now";
        const start = new Date(draft.start!);
        if (timed)
          start.setMinutes(start.getMinutes() - start.getTimezoneOffset());
        setValues({
          title: draft.title!,
          description: draft.description!,
          category: draft.category!,
          price: draft.price!,
          duration: draft.duration!,
          location: draft.location!,
          start: timed ? "scheduled" : "now",
          startTime: timed ? start.toISOString().slice(0, 16) : "",
        });
        setFiles([]);
        setRemote(draft.photos);
        setScheduled(timed);
        setErrors({
          general:
            "Draft changed. Review the updated listing before publishing.",
        });
      }
      setReview({ draft, revision, images, price });
      window.scrollTo(0, 0);
      return;
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = new FormData(event.currentTarget);
    const value = (key: string) => String(form.get(key) ?? "");
    const local = new Date(value("startTime"));
    const draft: Draft = {
      title: value("title"),
      description: value("description"),
      category: value("category"),
      location: value("location"),
      price: value("price"),
      duration: value("duration"),
      start: scheduled
        ? isNaN(local.valueOf())
          ? ""
          : local.toISOString()
        : value("start"),
      photos: files.length
        ? files.map((file) => ({
            content_type: photoType(file),
            size_bytes: file.size,
          }))
        : remote,
    };
    setErrors({});
    setPending("Checking listing…");
    try {
      const csrf = await getSessionCsrf();
      const headers = { "X-CSRF-Token": csrf.csrf_token };
      const saved = id.current
        ? await updateDraft(
            id.current,
            { ...draft, retained: retained.current },
            { headers },
          )
        : await createDraft(draft, {
            headers: { ...headers, "X-Expected-Member": openingMember },
          });
      id.current = saved.id;
      retained.current = saved.photo_ids;
      setPending("Uploading photos…");
      const uploads = await Promise.allSettled(
        saved.uploads.map((url, i) =>
          url
            ? uploadPhoto(url, files[i], photoType(files[i]))
            : Promise.resolve(),
        ),
      );
      if (uploads.some((result) => result.status === "rejected"))
        throw new ApiError(503);
      setPending("Checking photos…");
      setValues(
        Object.fromEntries(
          Array.from(form.entries()).filter(
            (entry): entry is [string, string] => typeof entry[1] === "string",
          ),
        ),
      );
      await showPreview(saved.id, headers, saved.revision);
    } catch (e) {
      if (
        e instanceof ApiError &&
        e.status === 403 &&
        e.detail === "Session changed"
      ) {
        setAccountChanged(true);
        return;
      }
      setErrors(
        e instanceof ApiError && e.fields
          ? e.fields
          : { general: (e instanceof ApiError && e.detail) || failure },
      );
    } finally {
      setPending("");
    }
  }
  async function publish() {
    if (!id.current || pending || !review) return;
    setErrors({});
    setPending("Publishing…");
    const signal = AbortSignal.timeout(10000);
    try {
      const csrf = await getSessionCsrf({ signal });
      setUncertain(true);
      for (;;) {
        const lot = await publishListing(
          id.current,
          { revision: review.revision },
          {
            headers: { "X-CSRF-Token": csrf.csrf_token },
            signal,
          },
        );
        if (lot.released) {
          setPublished(lot);
          window.scrollTo(0, 0);
          break;
        }
        await pause();
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setUncertain(false);
        setPending("Refreshing preview…");
        try {
          const csrf = await getSessionCsrf();
          await showPreview(
            id.current,
            { "X-CSRF-Token": csrf.csrf_token },
            review.revision,
          );
          return;
        } catch (refreshError) {
          e = refreshError;
        }
      }
      if (e instanceof ApiError && e.fields) {
        setUncertain(false);
        edit();
        setErrors(e.fields);
      } else
        setErrors({ general: (e instanceof ApiError && e.detail) || failure });
    } finally {
      setPending("");
    }
  }
  if (accountChanged)
    return (
      <main className={styles.sell}>
        <h1>Create a listing</h1>
        <section className={`surface stack ${styles.narrow}`}>
          <p role="alert">
            Your signed-in account changed. This draft wasn’t saved.
          </p>
          <button
            className="action primary"
            onClick={() => window.location.reload()}
          >
            Reopen listing form
          </button>
        </section>
      </main>
    );
  if (published)
    return <Confirmation lot={published} title={review?.draft.title ?? ""} />;
  return (
    <main className={styles.sell}>
      {!review && (
        <>
          <h1>{hasFieldErrors ? "Listing validation" : "Create a listing"}</h1>
          <form
            className={`surface stack ${styles.wide}`}
            onInput={(event) => {
              const name = (event.target as HTMLInputElement).name;
              const key = name === "startTime" ? "start" : name;
              if (errors[key]) {
                const next = { ...errors };
                delete next[key];
                setErrors(next);
              }
            }}
            noValidate
            onSubmit={submit}
          >
            <div
              ref={fieldsRef}
              className={styles.fields}
              onFocus={(event) => {
                const field = event.target;
                field.closest("label")?.scrollIntoView({
                  block: field.ariaInvalid ? "center" : "nearest",
                });
              }}
            >
              <fieldset disabled={!!pending}>
                <div className="stack">
                  <label>
                    Title<small>Required · max 80 characters</small>
                    <input
                      name="title"
                      {...feedback("title")}
                      defaultValue={values.title}
                      required
                    />
                    {error("title")}
                  </label>
                  <label>
                    Description<small>Required · max 2,000 characters</small>
                    <textarea
                      rows={3}
                      name="description"
                      {...feedback("description")}
                      defaultValue={values.description}
                      required
                    />
                    {error("description")}
                  </label>
                  <label>
                    Category<small>Required · choose one</small>
                    <select
                      name="category"
                      {...feedback("category")}
                      defaultValue={values.category}
                      required
                    >
                      <option value="">Choose a category</option>
                      {[
                        "Cameras",
                        "Cars",
                        "Watches",
                        "Design",
                        "Audio",
                        "Art",
                        "Collectibles",
                      ].map((c) => (
                        <option key={c}>{c}</option>
                      ))}
                    </select>
                    {error("category")}
                  </label>
                  <label>
                    Location<small>Optional · max 80 characters</small>
                    <input
                      name="location"
                      {...feedback("location")}
                      defaultValue={values.location}
                    />
                    {error("location")}
                  </label>
                </div>
                <div className="stack">
                  <label>
                    Photos
                    <small>
                      Required · 1–8 JPEG, PNG or HEIC · up to 10 MB each
                    </small>
                    <input
                      name="photos"
                      {...feedback("photos")}
                      ref={(input) => {
                        if (input && files.length && !input.files?.length) {
                          const selection = new DataTransfer();
                          files.forEach((file) => selection.items.add(file));
                          input.files = selection.files;
                        }
                      }}
                      type="file"
                      multiple
                      required
                      accept=".jpg,.jpeg,.png,.heic"
                      onChange={(e) => {
                        retained.current = [];
                        setRemote([]);
                        setFiles(Array.from(e.target.files ?? []));
                      }}
                    />
                    {error("photos")}
                  </label>
                  {!!remote?.length && (
                    <p id={photoNote} className="muted">
                      {remote.length} saved photos retained. Select files to
                      replace them.
                    </p>
                  )}
                  {files.length > 0 && (
                    <p id={photoNote} className="muted">
                      {!errors.photos &&
                        (files.length === 1
                          ? "Retained draft photo · "
                          : "Retained draft photos · ")}
                      {files.map((f) => f.name).join(", ")} ·{" "}
                      {errors.photos
                        ? "Choose valid photos to replace this selection."
                        : "No need to reselect."}
                    </p>
                  )}
                  <label className={styles.priceField}>
                    Starting price
                    <small>Required · $1.00–$10,000.00 in USD</small>
                    <input
                      name="price"
                      {...feedback("price")}
                      defaultValue={values.price}
                      inputMode="decimal"
                      required
                    />
                    {error("price")}
                  </label>
                  <label>
                    Duration<small>Required</small>
                    <select
                      name="duration"
                      {...feedback("duration")}
                      defaultValue={values.duration ?? "3"}
                      required
                    >
                      {[1, 3, 5, 7].map((n) => (
                        <option key={n} value={n}>
                          {n} {n === 1 ? "day" : "days"}
                        </option>
                      ))}
                    </select>
                    {error("duration")}
                  </label>
                  <label>
                    Start<small>Required</small>
                    <select
                      name="start"
                      defaultValue={values.start}
                      required
                      onChange={(e) =>
                        setScheduled(e.target.value === "scheduled")
                      }
                    >
                      <option value="now">Start now</option>
                      <option value="scheduled">Schedule</option>
                    </select>
                  </label>
                  <label>
                    Scheduled start
                    <small>
                      Required when scheduled · within seven days in your local
                      time
                    </small>
                    <input
                      name="startTime"
                      {...feedback("start")}
                      defaultValue={values.startTime}
                      type="datetime-local"
                      disabled={!scheduled}
                      required={scheduled}
                    />
                    {error("start")}
                  </label>
                </div>
              </fieldset>
            </div>
            <div className={styles.submit} ref={placePreview}>
              {error("general")}
              <button
                className="action primary"
                aria-live="polite"
                disabled={!!pending}
              >
                {pending || "Preview listing"}
              </button>
            </div>
          </form>
        </>
      )}
      {review && (
        <>
          <h1>{scheduled ? "Preview scheduled listing" : "Preview listing"}</h1>
          <section className={"surface stack " + styles.narrow}>
            <Preview review={review} />
            {error("general")}
            <div className="actions">
              <button
                className="action"
                disabled={!!pending || uncertain}
                onClick={edit}
              >
                Edit listing
              </button>
              <button
                className="action primary"
                disabled={!!pending}
                aria-live="polite"
                onClick={publish}
              >
                {pending ||
                  (scheduled ? "Publish scheduled listing" : "Publish listing")}
              </button>
            </div>
          </section>
        </>
      )}
    </main>
  );
}
