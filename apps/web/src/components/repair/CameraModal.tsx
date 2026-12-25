import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";

/**
 * Accessible dialog that holds the live camera viewfinder. The camera lives in
 * a modal (not inline) so it only runs while the user is actively showing the
 * device, and it closes gracefully — a short fade, after which the contents
 * unmount so the camera stream is torn down promptly (CameraFeed stops its
 * tracks on unmount). Escape, the backdrop and the × button all dismiss it.
 *
 * Open/close is driven entirely by the `open` prop; the parent closes it both
 * on an explicit dismiss and automatically when the repair step moves on.
 */
export default function CameraModal({
  open,
  title,
  subtitle,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
}) {
  // `mounted` keeps the panel in the tree through the fade-out; `shown` drives
  // the enter/leave transition classes.
  const [mounted, setMounted] = useState(open);
  const [shown, setShown] = useState(open);
  const panelRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (open) {
      setMounted(true);
      const id = requestAnimationFrame(() => setShown(true));
      return () => cancelAnimationFrame(id);
    }
    setShown(false);
    const t = setTimeout(() => setMounted(false), 180);
    return () => clearTimeout(t);
  }, [open]);

  // Escape to close + lock background scroll while the dialog is up.
  useEffect(() => {
    if (!mounted) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prevOverflow;
    };
  }, [mounted, onClose]);

  // Move focus into the dialog once it's shown.
  useEffect(() => {
    if (shown) panelRef.current?.focus();
  }, [shown]);

  const stop = useCallback((e: React.MouseEvent) => e.stopPropagation(), []);

  if (!mounted) return null;

  return (
    <div
      className={`fixed inset-0 z-50 flex items-end justify-center transition-opacity duration-150 sm:items-center sm:p-4 ${
        shown ? "opacity-100" : "opacity-0"
      }`}
    >
      {/* Backdrop — click to dismiss (keyboard users have Escape and the ×). */}
      <div
        className="absolute inset-0 bg-black/60"
        aria-hidden="true"
        onClick={onClose}
      />
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        tabIndex={-1}
        onClick={stop}
        className={`relative w-full max-w-md rounded-t-2xl bg-white p-4 shadow-xl outline-none transition-transform duration-150 sm:rounded-2xl ${
          shown ? "translate-y-0" : "translate-y-6"
        }`}
      >
        <div className="mb-3 flex items-start justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-ink">{title}</h2>
            {subtitle && <p className="mt-0.5 text-xs text-muted">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close camera"
            className="-m-1 shrink-0 rounded-full p-1 text-2xl leading-none text-muted hover:bg-brand-50"
          >
            ×
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
