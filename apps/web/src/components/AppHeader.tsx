import { useEffect, useRef, useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { NAV_ITEMS } from "../lib/nav.ts";

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `rounded-lg px-3 py-2 text-sm font-medium no-underline transition-colors ${
    isActive
      ? "bg-brand-50 text-brand-800"
      : "text-ink hover:bg-gray-100 hover:text-ink"
  }`;

function Brand({ onClick }: { onClick?: () => void }) {
  return (
    <Link
      to="/"
      onClick={onClick}
      className="flex items-center gap-2 font-semibold no-underline text-ink"
    >
      <img src="/icon.svg" alt="" aria-hidden="true" className="h-7 w-7" />
      <span className="text-base">
        FixFirst
        <span className="ml-2 hidden align-middle text-xs font-normal text-muted sm:inline">
          grounded repair diagnosis
        </span>
      </span>
    </Link>
  );
}

/**
 * Responsive app header: brand + inline nav on desktop (md+), a focus-trapped
 * slide-down menu on mobile. The menu closes on Escape, on navigating, and on
 * backdrop click, and returns focus to the toggle (ui-guidelines §5).
 */
export default function AppHeader() {
  const [open, setOpen] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);
  const toggleRef = useRef<HTMLButtonElement>(null);

  // Focus management + focus trap + Escape, only while the menu is open.
  useEffect(() => {
    if (!open) return;
    const panel = panelRef.current;
    // Move focus into the panel.
    const focusables = () =>
      panel
        ? Array.from(
            panel.querySelectorAll<HTMLElement>(
              'a[href], button:not([disabled])',
            ),
          )
        : [];
    focusables()[0]?.focus();

    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        e.preventDefault();
        setOpen(false);
        return;
      }
      if (e.key !== "Tab") return;
      const items = focusables();
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      const active = document.activeElement;
      if (e.shiftKey && active === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && active === last) {
        e.preventDefault();
        first.focus();
      }
    }

    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  // Return focus to the toggle when the menu closes.
  useEffect(() => {
    if (!open) toggleRef.current?.focus();
  }, [open]);

  return (
    <header className="sticky top-0 z-20 border-b border-line bg-white/90 backdrop-blur print:hidden">
      <div className="mx-auto flex max-w-content items-center justify-between gap-4 px-4 py-3">
        <Brand />

        {/* Desktop nav */}
        <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={linkClass}>
              {item.label}
            </NavLink>
          ))}
        </nav>

        {/* Mobile toggle */}
        <button
          ref={toggleRef}
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-controls="mobile-menu"
          aria-label={open ? "Close menu" : "Open menu"}
          className="tap-target inline-flex items-center justify-center rounded-lg border border-line px-3 text-ink hover:bg-gray-100 md:hidden"
        >
          <span aria-hidden="true" className="text-lg">
            {open ? "✕" : "☰"}
          </span>
        </button>
      </div>

      {/* Mobile menu */}
      {open && (
        <div className="md:hidden">
          {/* Backdrop */}
          <button
            type="button"
            aria-label="Close menu"
            tabIndex={-1}
            onClick={() => setOpen(false)}
            className="fixed inset-0 z-10 cursor-default bg-black/20"
          />
          <div
            id="mobile-menu"
            ref={panelRef}
            role="dialog"
            aria-modal="true"
            aria-label="Menu"
            className="relative z-20 animate-fade-in border-b border-line bg-white px-4 pb-4 pt-1 shadow-lift"
          >
            <nav aria-label="Primary" className="flex flex-col gap-1">
              {NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setOpen(false)}
                  className={({ isActive }) =>
                    `tap-target flex items-center rounded-lg px-3 py-2.5 text-base font-medium no-underline ${
                      isActive
                        ? "bg-brand-50 text-brand-800"
                        : "text-ink hover:bg-gray-100"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>
        </div>
      )}
    </header>
  );
}
