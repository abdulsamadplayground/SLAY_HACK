import { useState, type FormEvent } from "react";
import { CATEGORIES, TEXT_MAX, type CategoryId } from "../../lib/intakeLimits.ts";
import type { IntakeRequest } from "../../types/apiReport.ts";
import MediaUpload, { type MediaState } from "./MediaUpload.tsx";

const PLACEHOLDER =
  "e.g. My vacuum lost most of its suction over the last week. No strange smell. It still turns on normally.";

/**
 * Intake form (S6): category + guided text (required) + optional photos/audio +
 * consent. Mobile-first, keyboard-navigable, labelled. On submit it builds the
 * JSON IntakeRequest the API accepts (text + flags; media is local-only for now).
 */
export default function IntakeForm({
  onSubmit,
  submitting,
}: {
  onSubmit: (intake: IntakeRequest) => void;
  submitting: boolean;
}) {
  const [category, setCategory] = useState<CategoryId | "">("");
  const [text, setText] = useState("");
  const [media, setMedia] = useState<MediaState>({ photos: [], audio: null });
  const [consent, setConsent] = useState(false);
  const [touched, setTouched] = useState(false);

  const categoryError = touched && !category;
  const textError = touched && text.trim().length < 10;
  const consentError = touched && !consent;
  const canSubmit = !!category && text.trim().length >= 10 && consent;

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (!canSubmit) return;
    onSubmit({
      category,
      text: text.trim(),
      photo_flags: [],
      audio_flags: [],
      ocr_text: "",
    });
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-6">
      {/* Category */}
      <fieldset>
        <legend className="mb-2 text-sm font-semibold">
          What kind of device is it?
        </legend>
        <div className="grid gap-2" role="radiogroup" aria-label="Device category">
          {CATEGORIES.map((c) => {
            const active = category === c.id;
            return (
              <button
                key={c.id}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => setCategory(c.id)}
                className={`tap-target flex items-center gap-3 rounded-lg border px-3 py-2 text-left ${
                  active
                    ? "border-verdict-safe bg-verdict-safe-bg font-medium"
                    : "border-gray-300 hover:bg-gray-50"
                }`}
              >
                <span aria-hidden="true" className="text-lg">
                  {c.icon}
                </span>
                {c.label}
              </button>
            );
          })}
        </div>
        {categoryError && (
          <p role="alert" className="mt-1 text-sm text-verdict-danger">
            Please pick a category.
          </p>
        )}
      </fieldset>

      {/* Text */}
      <div>
        <label htmlFor="fault-text" className="mb-1 block text-sm font-semibold">
          What's going wrong?
        </label>
        <p id="fault-help" className="mb-2 text-xs text-muted">
          Describe the fault: what it does, any sounds or smells, and when it
          started. The more detail, the better the match.
        </p>
        <textarea
          id="fault-text"
          value={text}
          onChange={(e) => setText(e.target.value.slice(0, TEXT_MAX))}
          rows={5}
          placeholder={PLACEHOLDER}
          aria-describedby="fault-help"
          aria-invalid={textError || undefined}
          className="w-full rounded-lg border border-gray-300 p-3 text-sm focus:border-verdict-safe"
        />
        <div className="mt-1 flex justify-between text-xs text-muted">
          <span>
            {textError && (
              <span role="alert" className="text-verdict-danger">
                Please add a little more detail (at least 10 characters).
              </span>
            )}
          </span>
          <span>
            {text.length}/{TEXT_MAX}
          </span>
        </div>
      </div>

      {/* Media */}
      <MediaUpload value={media} onChange={setMedia} />

      {/* Consent */}
      <div className="rounded-lg border border-gray-200 bg-gray-50 p-3">
        <label className="flex items-start gap-2 text-sm">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            className="mt-1 h-4 w-4"
            aria-invalid={consentError || undefined}
          />
          <span>
            I understand this is <strong>anonymous</strong> — no account, no
            sign-in. My description is used only to produce this diagnosis, and
            FixFirst offers guidance, not a certified inspection.
          </span>
        </label>
        {consentError && (
          <p role="alert" className="mt-1 text-sm text-verdict-danger">
            Please accept to continue.
          </p>
        )}
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="tap-target flex w-full items-center justify-center rounded-lg bg-verdict-safe px-4 py-3 font-semibold text-white disabled:opacity-60"
      >
        {submitting ? "Diagnosing…" : "Get my diagnosis"}
      </button>
    </form>
  );
}
