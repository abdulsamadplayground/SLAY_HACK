import type { Control } from "../../lib/repair.ts";
import type { RepairEventType } from "../../types/report.ts";
import Button from "../ui/Button.tsx";

const VARIANT: Record<Control["kind"], "primary" | "secondary" | "ghost"> = {
  primary: "primary",
  secondary: "secondary",
  danger: "ghost",
};

/** Renders a row of controls as buttons. Pure: the parent supplies the list
 *  (from lib/repair) and handles the event. */
export default function SessionControls({
  controls,
  onEvent,
  busy = false,
}: {
  controls: Control[];
  onEvent: (event: RepairEventType, capturesFrame: boolean) => void;
  busy?: boolean;
}) {
  if (controls.length === 0) return null;
  return (
    <div className="flex flex-wrap gap-2">
      {controls.map((c) => (
        <Button
          key={`${c.event}-${c.label}`}
          variant={VARIANT[c.kind]}
          disabled={busy}
          onClick={() => onEvent(c.event, Boolean(c.capturesFrame))}
          className={c.kind === "danger" ? "!text-verdict-danger" : ""}
        >
          {c.label}
        </Button>
      ))}
    </div>
  );
}
