import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import CameraModal from "../CameraModal.tsx";

describe("CameraModal", () => {
  it("renders nothing while closed", () => {
    const html = renderToStaticMarkup(
      <CameraModal open={false} title="Show the result" onClose={() => {}}>
        <div>camera</div>
      </CameraModal>,
    );
    expect(html).toBe("");
  });

  it("renders an accessible dialog with title, subtitle and children when open", () => {
    const html = renderToStaticMarkup(
      <CameraModal
        open
        title="Show the result"
        subtitle="Hold the camera steady."
        onClose={() => {}}
      >
        <div>camera-feed-here</div>
      </CameraModal>,
    );
    expect(html).toContain('role="dialog"');
    expect(html).toContain('aria-modal="true"');
    expect(html).toContain("Show the result");
    expect(html).toContain("Hold the camera steady.");
    expect(html).toContain("camera-feed-here");
    // A labelled dismiss control is present.
    expect(html).toContain("Close camera");
  });
});
