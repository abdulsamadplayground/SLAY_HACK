import { describe, it, expect, afterEach } from "vitest";
import { act } from "react-dom/test-utils";
import { createRoot, type Root } from "react-dom/client";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import AppHeader from "../AppHeader.tsx";
import App from "../../App.tsx";
import DiagnosisReport from "../report/DiagnosisReport.tsx";
import { NAV_ITEMS } from "../../lib/nav.ts";
import { FIXTURES } from "../../fixtures/index.ts";

// Opt in to React's act() environment so client interactions are flushed.
(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT =
  true;

describe("primary navigation", () => {
  it("renders every nav item as a link", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <AppHeader />
      </MemoryRouter>,
    );
    for (const item of NAV_ITEMS) {
      expect(html).toContain(item.label);
      expect(html).toContain(`href="${item.to}"`);
    }
  });

  it("covers the expected routes", () => {
    const paths = NAV_ITEMS.map((i) => i.to);
    expect(paths).toEqual(["/", "/diagnose", "/how-it-works", "/passport"]);
  });
});

describe("routes resolve to their pages", () => {
  const cases: Array<[string, string]> = [
    ["/", "Find out if your device is worth repairing"],
    ["/diagnose", "wrong with your device"],
    ["/how-it-works", "How FixFirst works"],
  ];
  for (const [path, needle] of cases) {
    it(`${path} renders its page`, () => {
      const html = renderToStaticMarkup(
        <MemoryRouter initialEntries={[path]}>
          <App />
        </MemoryRouter>,
      );
      expect(html).toContain(needle);
    });
  }
});

describe("mobile menu open/close", () => {
  let container: HTMLDivElement;
  let root: Root;

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  function render() {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    act(() => {
      root.render(
        <MemoryRouter>
          <AppHeader />
        </MemoryRouter>,
      );
    });
  }

  const toggle = () =>
    container.querySelector<HTMLButtonElement>('[aria-controls="mobile-menu"]')!;
  const panel = () => container.querySelector('#mobile-menu');

  it("opens on toggle and closes on Escape", () => {
    render();

    // Closed initially.
    expect(panel()).toBeNull();
    expect(toggle().getAttribute("aria-expanded")).toBe("false");

    // Open.
    act(() => {
      toggle().dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });
    expect(panel()).not.toBeNull();
    expect(toggle().getAttribute("aria-expanded")).toBe("true");
    // The menu lists every nav item.
    for (const item of NAV_ITEMS) {
      expect(panel()!.textContent).toContain(item.label);
    }

    // Close on Escape.
    act(() => {
      document.dispatchEvent(
        new KeyboardEvent("keydown", { key: "Escape", bubbles: true }),
      );
    });
    expect(panel()).toBeNull();
    expect(toggle().getAttribute("aria-expanded")).toBe("false");
  });

  it("closes when a menu link is clicked", () => {
    render();
    act(() => {
      toggle().dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });
    const link = panel()!.querySelector<HTMLAnchorElement>("a[href]")!;
    act(() => {
      link.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });
    expect(panel()).toBeNull();
  });
});

describe("report still suppresses steps on DO_NOT_DIY", () => {
  const hardStop = FIXTURES.find(
    (f) => f.report.safety.verdict === "DO_NOT_DIY",
  );

  it("a DO_NOT_DIY fixture exists to exercise the guard", () => {
    expect(hardStop).toBeDefined();
  });

  it("renders no safe-steps section for DO_NOT_DIY", () => {
    if (!hardStop) return;
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <DiagnosisReport report={hardStop.report} />
      </MemoryRouter>,
    );
    expect(html).not.toContain("Safe next steps");
  });
});
