import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import VisionOverlay from "../VisionOverlay.tsx";
import type { AgentTurn, VerificationResult } from "../../../types/report.ts";

function turn(
  status: VerificationResult,
  source: "live" | "scripted",
  overrides: Partial<AgentTurn> = {},
): AgentTurn {
  return {
    intent: "verification",
    message: "Here is what I can see.",
    requested_view: null,
    proposed_action_id: "vac_empty_clear",
    verification_status: status,
    reasoning_summary: "",
    safety_flag: false,
    source,
    ...overrides,
  };
}

describe("VisionOverlay", () => {
  it("renders nothing without a frame", () => {
    expect(
      renderToStaticMarkup(
        <VisionOverlay frameUrl={null} turn={null} analyzing={false} />,
      ),
    ).toBe("");
  });

  it("shows the captured frame and an analysing state while the model looks", () => {
    const html = renderToStaticMarkup(
      <VisionOverlay frameUrl="blob:frame" turn={null} analyzing={true} />,
    );
    expect(html).toContain('src="blob:frame"');
    expect(html).toContain("Analysing the photo");
  });

  it("reads 'AI vision' during analysis when the session is live", () => {
    const html = renderToStaticMarkup(
      <VisionOverlay frameUrl="blob:frame" turn={null} analyzing={true} live />,
    );
    expect(html).toContain("AI vision");
    expect(html).not.toContain("Offline");
  });

  it("overlays a live confirmed verdict and the agent's words", () => {
    const html = renderToStaticMarkup(
      <VisionOverlay
        frameUrl="blob:frame"
        turn={turn("confirmed", "live", { message: "The filter is seated." })}
        analyzing={false}
      />,
    );
    expect(html).toContain("AI vision"); // live-vision badge
    expect(html).toContain("AI confirmed");
    expect(html).toContain("The filter is seated.");
  });

  it("surfaces a hazard flag on the frame", () => {
    const html = renderToStaticMarkup(
      <VisionOverlay
        frameUrl="blob:frame"
        turn={turn("failed", "live", { safety_flag: true })}
        analyzing={false}
      />,
    );
    expect(html).toContain("Hazard");
    expect(html).toContain("confirm this"); // "AI couldn't confirm this" (apostrophe is HTML-encoded)
  });

  it("is honest in guided mode — no claim that AI verified", () => {
    const html = renderToStaticMarkup(
      <VisionOverlay
        frameUrl="blob:frame"
        turn={turn("not_applicable", "scripted")}
        analyzing={false}
      />,
    );
    expect(html).toContain("Guided check"); // honest non-AI source badge
    expect(html).toContain("You confirm the result");
    expect(html).not.toContain("AI confirmed");
  });
});
