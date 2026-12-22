import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import ExplanationModeBadge from "../report/ExplanationModeBadge.tsx";
import DiagnosisReport from "../report/DiagnosisReport.tsx";
import { FIXTURES } from "../../fixtures/index.ts";

describe("explanation-mode badge", () => {
  it("labels an LLM-written explanation as AI", () => {
    const html = renderToStaticMarkup(<ExplanationModeBadge mode="llm" />);
    expect(html).toContain("AI explanation");
    expect(html).not.toContain("Template explanation");
  });

  it("labels a template explanation honestly", () => {
    const html = renderToStaticMarkup(<ExplanationModeBadge mode="template" />);
    expect(html).toContain("Template explanation");
    expect(html).not.toContain("AI explanation");
  });

  it("treats demo mode as a (non-AI) template explanation", () => {
    const html = renderToStaticMarkup(<ExplanationModeBadge mode="demo" />);
    expect(html).toContain("Template explanation");
  });

  it("defaults to the template label when mode is missing", () => {
    const html = renderToStaticMarkup(<ExplanationModeBadge />);
    expect(html).toContain("Template explanation");
    expect(html).not.toContain("AI explanation");
  });

  it("carries a text label, not colour alone", () => {
    // The visible word is present in the markup (an icon alone would not be).
    const llm = renderToStaticMarkup(<ExplanationModeBadge mode="llm" />);
    const tmpl = renderToStaticMarkup(<ExplanationModeBadge mode="template" />);
    expect(llm).toMatch(/AI explanation/);
    expect(tmpl).toMatch(/Template explanation/);
  });
});

describe("explanation-mode badge inside the full report", () => {
  const llm = FIXTURES.find((f) => f.report.mode === "llm");
  const template = FIXTURES.find((f) => f.report.mode === "template");

  it("fixtures exist to exercise both states", () => {
    expect(llm).toBeDefined();
    expect(template).toBeDefined();
  });

  it("shows the AI badge for an llm-mode report", () => {
    if (!llm) return;
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <DiagnosisReport report={llm.report} />
      </MemoryRouter>,
    );
    expect(html).toContain("AI explanation");
  });

  it("shows the template badge for a template-mode report", () => {
    if (!template) return;
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <DiagnosisReport report={template.report} />
      </MemoryRouter>,
    );
    expect(html).toContain("Template explanation");
  });
});
