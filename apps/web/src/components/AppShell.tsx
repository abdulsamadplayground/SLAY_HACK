import { Link } from "react-router-dom";
import type { ReactNode } from "react";

/**
 * Mobile-first app shell. Content is capped at max-w-app (448px) so the 360px
 * design target holds even on wide screens. A skip link and landmark roles keep
 * it screen-reader navigable (ui-guidelines §5).
 */
export default function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-gray-100">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:px-3 focus:py-2 focus:shadow"
      >
        Skip to content
      </a>

      <div className="mx-auto flex min-h-screen max-w-app flex-col bg-white shadow-sm">
        <header className="sticky top-0 z-10 border-b border-gray-200 bg-white/95 px-4 py-3 backdrop-blur print:hidden">
          <Link
            to="/"
            className="flex items-center gap-2 font-semibold no-underline text-ink"
          >
            <img src="/icon.svg" alt="" aria-hidden="true" className="h-7 w-7" />
            <span>
              FixFirst
              <span className="ml-2 align-middle text-xs font-normal text-muted">
                grounded repair diagnosis
              </span>
            </span>
          </Link>
        </header>

        <main id="main" className="flex-1 px-4 py-4">
          {children}
        </main>

        <footer className="border-t border-gray-200 px-4 py-3 text-xs text-muted print:hidden">
          Guidance, not a certified inspection. Repair data: Open Repair Alliance
          (CC BY-SA 4.0).
        </footer>
      </div>
    </div>
  );
}
