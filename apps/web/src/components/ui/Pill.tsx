import type { ReactNode } from "react";

type Tone = "neutral" | "brand" | "warning";

const TONES: Record<Tone, string> = {
  neutral: "bg-gray-100 text-muted",
  brand: "bg-brand-50 text-brand-800",
  warning: "bg-verdict-check-bg text-verdict-check",
};

/** A small status/label chip (e.g. the "Unverified" caveat tag). */
export default function Pill({
  tone = "neutral",
  className = "",
  children,
}: {
  tone?: Tone;
  className?: string;
  children: ReactNode;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${TONES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
