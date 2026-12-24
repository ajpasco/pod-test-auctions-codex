"use client";
import { useState, useRef, type FormEvent } from "react";
import {
  ApiError,
  createDraft,
  updateDraft,
  getSessionCsrf,
  previewDraft,
  publishListing,
  requestApi,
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

export function DraftForm() {
  const id = useRef<string | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [review, setReview] = useState<Review>();
  const [published, setPublished] = useState<Published>();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState("");
  const [scheduled, setScheduled] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  function edit() {
    setReview(undefined);
    window.scrollTo(0, 0);
  }
  function error(key: string) {
    return (
      errors[key] && (
        <span className="error" role="alert">
          {errors[key]}
        </span>
      )
    );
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
      photos: files.map((file) => ({
        content_type: photoType(file),
        size_bytes: file.size,
      })),
    };
    setErrors({});
    setPending("Checking listing…");
    const signal = AbortSignal.timeout(10000);
    try {
      const csrf = await getSessionCsrf({ signal });
      const options = { headers: { "X-CSRF-Token": csrf.csrf_token }, signal };
      const saved = id.current
        ? await updateDraft(id.current, draft, options)
        : await createDraft(draft, options);
      id.current = saved.id;
      setPending("Uploading photos…");
      await Promise.all(
        saved.uploads.map(async (url, i) => {
          const response = await requestApi(url, {
            method: "PUT",
            body: files[i],
            headers: { "Content-Type": photoType(files[i]) },
            credentials: "omit",
            signal,
          });
          if (!response.ok) throw new ApiError(response.status);
        }),
      );
      setPending("Checking photos…");
      for (;;) {
        const { images } = await previewDraft(saved.id, options);
        if (images.length) {
          setValues(
            Object.fromEntries(
              Array.from(form.entries()).filter(
                (entry): entry is [string, string] =>
                  typeof entry[1] === "string",
              ),
            ),
          );
          setReview({ draft, images, price: saved.price_cents });
          window.scrollTo(0, 0);
          break;
        }
        await pause();
      }
    } catch (e) {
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
    if (!id.current || pending) return;
    setErrors({});
    setPending("Publishing…");
    const signal = AbortSignal.timeout(10000);
    try {
      const csrf = await getSessionCsrf({ signal });
      setUncertain(true);
      for (;;) {
        const lot = await publishListing(id.current, {
          headers: { "X-CSRF-Token": csrf.csrf_token },
          signal,
        });
        if (lot.released) {
          setPublished(lot);
          window.scrollTo(0, 0);
          break;
        }
        await pause();
      }
    } catch (e) {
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
  if (published)
    return <Confirmation lot={published} title={review?.draft.title ?? ""} />;
  return (
    <main className={styles.sell}>
      {!review && (
        <div>
          <h1>Create a listing</h1>
          <form
            className={"surface stack " + styles.form}
            noValidate
            onSubmit={submit}
          >
            <fieldset disabled={!!pending}>
              <div className="stack">
                <label>
                  Title<small>Required · max 80 characters</small>
                  <input name="title" defaultValue={values.title} required />
                  {error("title")}
                </label>
                <label>
                  Description<small>Required · max 2,000 characters</small>
                  <textarea
                    rows={4}
                    name="description"
                    defaultValue={values.description}
                    required
                  />
                  {error("description")}
                </label>
                <label>
                  Category<small>Required · choose one</small>
                  <select
                    name="category"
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
                  <input name="location" defaultValue={values.location} />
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
                    onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
                  />
                  {error("photos")}
                </label>
                {files.length > 0 && (
                  <p className="muted">
                    {files.map((f) => f.name).join(", ")} ·{" "}
                    {errors.photos
                      ? "Choose valid photos to replace this selection."
                      : "Retained, no need to reselect."}
                  </p>
                )}
                <label>
                  Starting price
                  <small>Required · $1.00–$10,000.00 in USD</small>
                  <input
                    name="price"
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
                  <small>Required when scheduled · within seven days</small>
                  <input
                    name="startTime"
                    defaultValue={values.startTime}
                    type="datetime-local"
                    disabled={!scheduled}
                    required={scheduled}
                  />
                  {error("start")}
                </label>
              </div>
            </fieldset>
            <div className={styles.submit}>
              {error("general")}
              <button className="action primary" disabled={!!pending}>
                {pending || "Preview listing"}
              </button>
            </div>
          </form>
        </div>
      )}
      {review && (
        <section className="surface stack">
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
              onClick={publish}
            >
              {pending ||
                (scheduled ? "Publish scheduled listing" : "Publish listing")}
            </button>
          </div>
        </section>
      )}
    </main>
  );
}
