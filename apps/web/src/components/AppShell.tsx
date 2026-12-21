import type { ReactNode } from "react";
import AppHeader from "./AppHeader.tsx";
import AppFooter from "./AppFooter.tsx";

/**
 * App shell: a skip link, the responsive header, a landmark <main>, and the
 * footer. Width is governed per-page (landing goes full-bleed, intake is a
 * centered column, the report widens to two columns on desktop) so the shell
 * only sets vertical rhythm and the page background.
 */
export default function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-gray-50">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2 focus:shadow-lift"
      >
        Skip to content
      </a>

      <AppHeader />

      <main id="main" className="flex-1">
        {children}
      </main>

      <AppFooter />
    </div>
  );
}
