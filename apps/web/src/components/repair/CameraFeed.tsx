import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";

export interface CameraHandle {
  /** Capture the current view (or the chosen file) as a JPEG blob, or null. */
  capture: () => Promise<Blob | null>;
}

type Mode = "init" | "live" | "fallback";

/** Pure fallback view (no camera) — a file chooser used as the frame source.
 *  Exported so the no-camera path is testable without a DOM media stack. */
export function CameraFallbackView({
  inputId,
  fileName,
  onFile,
  reason,
}: {
  inputId: string;
  fileName: string | null;
  onFile: (file: File | null) => void;
  reason: string;
}) {
  return (
    <div className="rounded-xl border border-dashed border-line bg-white p-4 text-sm">
      <p className="font-medium text-ink">No camera available</p>
      <p className="mt-1 text-xs text-muted">{reason}</p>
      <label
        htmlFor={inputId}
        className="mt-3 inline-flex cursor-pointer items-center gap-2 rounded-lg border border-brand-200 bg-brand-50 px-3 py-2 text-sm font-medium text-brand-800"
      >
        {fileName ? "Choose a different photo" : "Choose a photo of the result"}
      </label>
      <input
        id={inputId}
        type="file"
        accept="image/jpeg,image/png"
        className="sr-only"
        onChange={(e) => onFile(e.target.files?.[0] ?? null)}
      />
      {fileName && (
        <p className="mt-2 truncate text-xs text-muted">Selected: {fileName}</p>
      )}
    </div>
  );
}

/**
 * Camera preview via getUserMedia with a graceful no-camera fallback: where the
 * camera is unavailable or blocked, the user chooses a photo instead, so the
 * flow still completes (this is also how the final user test supplies a sample
 * frame). Capture is exposed imperatively so the "show result" control can grab
 * the current frame. We only ever capture a single still — never a recording.
 */
const CameraFeed = forwardRef<CameraHandle, { enabled?: boolean }>(
  function CameraFeed({ enabled = true }, ref) {
    const videoRef = useRef<HTMLVideoElement | null>(null);
    const canvasRef = useRef<HTMLCanvasElement | null>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const fileRef = useRef<File | null>(null);
    const [mode, setMode] = useState<Mode>("init");
    const [reason, setReason] = useState("");
    const [fileName, setFileName] = useState<string | null>(null);

    useEffect(() => {
      let cancelled = false;
      const md = navigator?.mediaDevices;
      if (!enabled || !md?.getUserMedia) {
        setMode("fallback");
        setReason(
          "Your device or browser didn't offer a camera here — choose a photo of the result instead.",
        );
        return;
      }
      md.getUserMedia({ video: { facingMode: "environment" }, audio: false })
        .then((stream) => {
          if (cancelled) {
            stream.getTracks().forEach((t) => t.stop());
            return;
          }
          streamRef.current = stream;
          // Attaching here is not enough: at this point `mode` is still "init",
          // so the <video> element isn't mounted and videoRef.current is null.
          // The effect below attaches the stream once the element mounts in
          // "live" mode — otherwise the badge reads "Camera on" over a black
          // frame because srcObject was never set.
          setMode("live");
        })
        .catch(() => {
          setMode("fallback");
          setReason(
            "Camera access was blocked — you can choose a photo of the result instead.",
          );
        });
      return () => {
        cancelled = true;
        streamRef.current?.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      };
    }, [enabled]);

    // Attach the stream once the <video> is mounted (it only renders in "live"
    // mode). Keyed on `mode` so this runs right after setMode("live") mounts it.
    useEffect(() => {
      const v = videoRef.current;
      if (mode === "live" && v && streamRef.current && v.srcObject !== streamRef.current) {
        v.srcObject = streamRef.current;
        void v.play().catch(() => {});
      }
    }, [mode]);

    useImperativeHandle(ref, () => ({
      capture: async () => {
        if (mode === "live" && videoRef.current && canvasRef.current) {
          const v = videoRef.current;
          const c = canvasRef.current;
          c.width = v.videoWidth || 640;
          c.height = v.videoHeight || 480;
          const ctx = c.getContext("2d");
          if (!ctx) return fileRef.current;
          ctx.drawImage(v, 0, 0, c.width, c.height);
          return await new Promise<Blob | null>((resolve) =>
            c.toBlob((b) => resolve(b), "image/jpeg", 0.85),
          );
        }
        return fileRef.current;
      },
    }));

    return (
      <div className="space-y-2">
        {mode === "live" ? (
          <div className="relative overflow-hidden rounded-xl border border-line bg-black">
            <video
              ref={videoRef}
              playsInline
              muted
              className="h-48 w-full object-cover"
            />
            <span className="absolute left-2 top-2 flex items-center gap-1 rounded-full bg-black/60 px-2 py-0.5 text-[11px] font-medium text-white">
              <span className="h-2 w-2 animate-pulse rounded-full bg-red-500" />
              Camera on
            </span>
          </div>
        ) : (
          <CameraFallbackView
            inputId="camera-fallback"
            fileName={fileName}
            reason={reason || "Choose a photo of the result."}
            onFile={(f) => {
              fileRef.current = f;
              setFileName(f?.name ?? null);
            }}
          />
        )}
        <canvas ref={canvasRef} className="hidden" />
      </div>
    );
  },
);

export default CameraFeed;
