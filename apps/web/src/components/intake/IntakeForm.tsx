import { useState, type FormEvent } from "react";
import {
  CATEGORIES,
  TEXT_MAX,
  type CategoryId,
  type IntakeSubmission,
} from "../../lib/intakeLimits.ts";
import MediaUpload, { type MediaState } from "./MediaUpload.tsx";
import Button from "../ui/Button.tsx";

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
  onSubmit: (submission: IntakeSubmission) => void;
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
    if (!canSubmit || !category) return;
    onSubmit({
      category,
      text: text.trim(),
      photos: media.photos,
      audio: media.audio,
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
                className={`tap-target flex items-center gap-3 rounded-xl border px-4 py-3 text-left transition-colors ${
                  active
                    ? "border-brand-600 bg-brand-50 font-semibold text-brand-900 ring-1 ring-brand-600"
                    : "border-line bg-white hover:border-brand-300 hover:bg-brand-50/50"
                }`}
              >
                <span aria-hidden="true" className="text-xl">
                  {c.icon}
                </span>
                {c.label}
                {active && (
                  <span aria-hidden="true" className="ml-auto text-brand-700">
                    ✓
                  </span>
                )}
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
          className="w-full rounded-xl border border-line p-3 text-sm focus:border-brand-600 focus:ring-1 focus:ring-brand-600"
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
      <div className="rounded-xl border border-line bg-gray-50 p-4">
        <label className="flex items-start gap-3 text-sm">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            className="mt-0.5 h-5 w-5 accent-brand-700"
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

      <Button
        type="submit"
        size="lg"
        block
        loading={submitting}
        loadingText="Diagnosing…"
      >
        Get my diagnosis
      </Button>
    </form>
  );
}
