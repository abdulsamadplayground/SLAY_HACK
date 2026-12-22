import type { ReportMode } from "../../types/report.ts";
import Pill from "../ui/Pill.tsx";

/**
 * Honest, unobtrusive marker of how the explanation prose was produced:
 * "AI explanation" when the LLM wrote it, "Template explanation" otherwise
 * (template/demo modes, or when the API omits `mode` — an older backend or
 * template fallback). The meaning is carried by the text label (and icon),
 * never by colour alone (ui-guidelines §4). Numbers are never written by the
 * LLM; this badge only describes the surrounding prose.
 */
export default function ExplanationModeBadge({ mode }: { mode?: ReportMode }) {
  const isLlm = mode === "llm";
  const label = isLlm ? "AI explanation" : "Template explanation";
  return (
    <Pill tone={isLlm ? "brand" : "neutral"} className="print:border print:border-line">
      <span aria-hidden="true">{isLlm ? "✨" : "📄"}</span>
      {label}
    </Pill>
  );
}
