import { describe, it, expect, vi, afterEach } from "vitest";
import {
  buildCaseFormData,
  friendlyError,
  postCaseMultipart,
  postCase,
  ApiError,
} from "../api.ts";
import type { IntakeSubmission } from "../intakeLimits.ts";

function jpeg(name: string): File {
  return new File([new Uint8Array([0xff, 0xd8, 0xff])], name, {
    type: "image/jpeg",
  });
}

const submission: IntakeSubmission = {
  category: "vacuum_cleaner",
  text: "lost suction",
  photos: [jpeg("a.jpg"), jpeg("b.jpg")],
  audio: new File([new Uint8Array([1, 2, 3])], "clip.webm", {
    type: "audio/webm",
  }),
};

afterEach(() => vi.unstubAllGlobals());

describe("buildCaseFormData", () => {
  it("builds multipart fields the server routes by content-type", () => {
    const fd = buildCaseFormData(submission);
    expect(fd.get("category")).toBe("vacuum_cleaner");
    expect(fd.get("text")).toBe("lost suction");
    const photos = fd.getAll("photo");
    expect(photos).toHaveLength(2);
    expect((photos[0] as File).type).toBe("image/jpeg");
    const audio = fd.get("audio") as File;
    expect(audio.type).toBe("audio/webm");
  });

  it("omits audio when none attached", () => {
    const fd = buildCaseFormData({ ...submission, audio: null });
    expect(fd.get("audio")).toBeNull();
    expect(fd.getAll("photo")).toHaveLength(2);
  });
});

describe("friendlyError", () => {
  it("maps each documented status to a message", () => {
    expect(friendlyError(0)).toMatch(/couldn't reach/i);
    expect(friendlyError(400)).toMatch(/category is required/i);
    expect(friendlyError(413)).toMatch(/too large/i);
    expect(friendlyError(415)).toMatch(/JPEG or PNG/i);
    expect(friendlyError(422)).toMatch(/couldn't process/i);
    expect(friendlyError(500)).toMatch(/error \(500\)/i);
  });
});

describe("postCaseMultipart error handling", () => {
  it("sends a FormData body and rejects 413 with a friendly ApiError", async () => {
    const fetchMock = vi.fn(
      async (_url: string, _init?: RequestInit) => new Response("", { status: 413 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(postCaseMultipart(submission)).rejects.toMatchObject({
      status: 413,
    });
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect(init.body).toBeInstanceOf(FormData);
    // Browser must set the multipart boundary itself — we must not.
    expect(init.headers).toBeUndefined();
  });

  it("maps 415 to the unsupported-type message", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("", { status: 415 })));
    await expect(postCaseMultipart(submission)).rejects.toThrow(/JPEG or PNG/i);
  });

  it("wraps a network failure as ApiError status 0", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("network down");
      }),
    );
    await expect(postCase({ category: "vacuum_cleaner", text: "x" })).rejects.toBeInstanceOf(
      ApiError,
    );
  });

  it("returns the parsed report on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ request_id: "r1" }), { status: 200 })),
    );
    const report = await postCaseMultipart(submission);
    expect(report.request_id).toBe("r1");
  });
});
