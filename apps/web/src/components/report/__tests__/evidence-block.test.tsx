import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import WhatWeNoticed from "../WhatWeNoticed.tsx";

describe("WhatWeNoticed (uploaded-media findings)", () => {
  it("renders photo + audio findings with the unverified caveat", () => {
    const html = renderToStaticMarkup(
      <WhatWeNoticed
        evidence={{
          text: "",
          photos: [
            { label: "photo", note: "image_blurry", unverified: true },
            { label: "photo", note: "no safety-relevant features detected", unverified: true },
          ],
          audio: { descriptor: "steady hum", unverified: true },
        }}
      />,
    );
    expect(html).toContain("What your photo and audio showed");
    expect(html).toContain("Unverified");
    expect(html).toContain("image_blurry");
    expect(html).toContain("no safety-relevant features detected");
    expect(html).toContain("steady hum");
  });

  it("renders nothing when there is no media evidence", () => {
    expect(renderToStaticMarkup(<WhatWeNoticed />)).toBe("");
    expect(
      renderToStaticMarkup(
        <WhatWeNoticed evidence={{ text: "x", photos: [], audio: undefined }} />,
      ),
    ).toBe("");
  });
});
