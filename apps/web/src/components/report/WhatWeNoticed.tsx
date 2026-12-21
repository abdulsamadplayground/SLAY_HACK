import type { EvidenceBlock } from "../../types/report.ts";

/**
 * The "what we noticed / what we heard" panel. Photo and audio findings are
 * always labelled UNVERIFIED (ui-guidelines §10). Renders nothing when there is
 * no photo/audio evidence — the app must work with no media (template mode).
 */
export default function WhatWeNoticed({
  evidence,
}: {
  evidence?: EvidenceBlock;
}) {
  const photos = evidence?.photos ?? [];
  const audio = evidence?.audio;
  if (photos.length === 0 && !audio) return null;

  return (
    <div className="rounded-lg border border-gray-200 bg-gray-50 p-3">
      <p className="flex items-center gap-2 text-sm font-semibold">
        What we noticed
        <span className="rounded bg-gray-200 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-muted">
          Unverified
        </span>
      </p>
      <ul className="mt-2 space-y-1.5 text-sm text-ink">
        {photos.map((p, i) => (
          <li key={`photo-${i}`} className="flex items-start gap-2">
            <span aria-hidden="true">📷</span>
            <span>{p.note}</span>
          </li>
        ))}
        {audio && (
          <li className="flex items-start gap-2">
            <span aria-hidden="true">🔊</span>
            <span>
              {audio.descriptor}
              {audio.note && (
                <span className="text-muted"> ({audio.note})</span>
              )}
            </span>
          </li>
        )}
      </ul>
      <p className="mt-2 text-xs text-muted">
        These are automated guesses from your photo/audio and may be wrong. They
        never change the safety verdict.
      </p>
    </div>
  );
}
