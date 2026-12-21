import type { EvidenceBlock } from "../../types/report.ts";

/**
 * "What your photo and audio showed" — the findings the extractors returned for
 * the media the user uploaded. Always labelled UNVERIFIED (ui-guidelines §10):
 * without a hazard-CV backend these notes are informational (e.g. "image_blurry",
 * "no safety-relevant features detected"). Renders nothing when there is no
 * photo/audio evidence — the app must work with no media (template mode).
 */
export default function WhatWeNoticed({
  evidence,
}: {
  evidence?: EvidenceBlock;
}) {
  const photos = evidence?.photos ?? [];
  const audio = evidence?.audio;
  const audioText = audio ? audio.descriptor || audio.note || "" : "";
  const hasPhotoNotes = photos.some((p) => p.note || p.label);
  if (!hasPhotoNotes && !audioText) return null;

  return (
    <div className="rounded-lg border border-gray-200 bg-gray-50 p-3">
      <p className="flex items-center gap-2 text-sm font-semibold">
        What your photo and audio showed
        <span className="rounded bg-gray-200 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-muted">
          Unverified
        </span>
      </p>
      <ul className="mt-2 space-y-1.5 text-sm text-ink">
        {photos.map((p, i) => (
          <li key={`photo-${i}`} className="flex items-start gap-2">
            <span aria-hidden="true">📷</span>
            <span>{p.note || p.label}</span>
          </li>
        ))}
        {audioText && (
          <li className="flex items-start gap-2">
            <span aria-hidden="true">🔊</span>
            <span>
              {audio?.descriptor || audio?.note}
              {audio?.descriptor && audio?.note && (
                <span className="text-muted"> ({audio.note})</span>
              )}
            </span>
          </li>
        )}
      </ul>
      <p className="mt-2 text-xs text-muted">
        These are automated readings of your photo/audio and may be wrong. They
        never relax the safety verdict.
      </p>
    </div>
  );
}
