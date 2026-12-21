import { useEffect, useRef, useState } from "react";
import { PHOTO, AUDIO, prettyBytes } from "../../lib/intakeLimits.ts";

export interface MediaState {
  photos: File[];
  audio: File | null;
}

/**
 * Optional photo + audio capture for intake. Validates type/size/count
 * client-side to match the upload contract (JPEG/PNG images, audio/*). When the
 * user submits, these files are sent as multipart to POST /api/cases, where they
 * are EXIF-stripped, extracted and returned as unverified findings. Audio
 * supports record (MediaRecorder) or upload, capped at 30s, with a visible
 * recording state (ui-guidelines §2).
 */
export default function MediaUpload({
  value,
  onChange,
}: {
  value: MediaState;
  onChange: (next: MediaState) => void;
}) {
  const [error, setError] = useState<string | null>(null);

  function addPhotos(files: FileList | null) {
    if (!files) return;
    setError(null);
    const incoming = Array.from(files);
    const next = [...value.photos];
    for (const f of incoming) {
      if (!PHOTO.accept.includes(f.type)) {
        setError(`${f.name}: unsupported image type.`);
        continue;
      }
      if (f.size > PHOTO.maxBytes) {
        setError(`${f.name}: larger than ${prettyBytes(PHOTO.maxBytes)}.`);
        continue;
      }
      if (next.length >= PHOTO.maxCount) {
        setError(`At most ${PHOTO.maxCount} photos.`);
        break;
      }
      next.push(f);
    }
    onChange({ ...value, photos: next });
  }

  function removePhoto(i: number) {
    const next = value.photos.filter((_, idx) => idx !== i);
    onChange({ ...value, photos: next });
  }

  function setAudio(f: File | null) {
    setError(null);
    if (f && f.size > AUDIO.maxBytes) {
      setError(`Audio is larger than ${prettyBytes(AUDIO.maxBytes)}.`);
      return;
    }
    onChange({ ...value, audio: f });
  }

  return (
    <div className="space-y-4">
      <PhotoField
        photos={value.photos}
        onAdd={addPhotos}
        onRemove={removePhoto}
      />
      <AudioField audio={value.audio} onSet={setAudio} onError={setError} />

      {error && (
        <p role="alert" className="text-sm text-verdict-danger">
          {error}
        </p>
      )}

      <p className="rounded-lg bg-gray-50 p-3 text-xs text-muted">
        Photos and audio are analysed for safety-relevant clues and the findings
        are shown with your report. Findings are automated and labelled{" "}
        <strong>unverified</strong>. Images have their location and camera
        metadata stripped before analysis, and uploads are deleted after
        processing.
      </p>
    </div>
  );
}

function PhotoField({
  photos,
  onAdd,
  onRemove,
}: {
  photos: File[];
  onAdd: (f: FileList | null) => void;
  onRemove: (i: number) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const full = photos.length >= PHOTO.maxCount;
  return (
    <div>
      <p className="mb-1 text-sm font-medium">
        Photos <span className="font-normal text-muted">(optional, up to {PHOTO.maxCount})</span>
      </p>
      <input
        ref={inputRef}
        type="file"
        accept={PHOTO.acceptAttr}
        multiple
        className="sr-only"
        onChange={(e) => {
          onAdd(e.target.files);
          e.target.value = "";
        }}
      />
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        disabled={full}
        onDragOver={(e) => {
          if (full) return;
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          if (!full) onAdd(e.dataTransfer.files);
        }}
        className={`flex w-full flex-col items-center justify-center gap-1 rounded-xl border-2 border-dashed px-4 py-5 text-sm transition-colors disabled:opacity-50 ${
          dragging
            ? "border-brand-500 bg-brand-50"
            : "border-line hover:border-brand-400 hover:bg-brand-50/50"
        }`}
      >
        <span aria-hidden="true" className="text-xl text-brand-700">
          +
        </span>
        <span className="font-medium text-ink">
          {full ? "Photo limit reached" : "Add a photo"}
        </span>
        <span className="text-xs text-muted">
          {full ? `Up to ${PHOTO.maxCount}` : "Tap to choose, or drop an image here"}
        </span>
      </button>
      {photos.length > 0 && (
        <ul className="mt-2 grid grid-cols-3 gap-2">
          {photos.map((f, i) => (
            <li key={i} className="relative">
              <PhotoThumb file={f} />
              <button
                type="button"
                onClick={() => onRemove(i)}
                aria-label={`Remove photo ${i + 1}`}
                className="tap-target absolute right-1 top-1 flex h-7 w-7 items-center justify-center rounded-full bg-black/60 text-white"
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function PhotoThumb({ file }: { file: File }) {
  const [url, setUrl] = useState<string>("");
  useEffect(() => {
    const u = URL.createObjectURL(file);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);
  return (
    <img
      src={url}
      alt={file.name}
      className="aspect-square w-full rounded-xl border border-line object-cover"
    />
  );
}

function AudioField({
  audio,
  onSet,
  onError,
}: {
  audio: File | null;
  onSet: (f: File | null) => void;
  onError: (msg: string | null) => void;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [recording, setRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>("");

  useEffect(() => {
    if (!audio) {
      setPreviewUrl("");
      return;
    }
    const u = URL.createObjectURL(audio);
    setPreviewUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [audio]);

  // Stop everything on unmount.
  useEffect(() => stopTimer, []);

  function stopTimer() {
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }

  async function startRecording() {
    onError(null);
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      onError("Recording isn't supported here — upload a clip instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      chunksRef.current = [];
      rec.ondataavailable = (e) => e.data.size > 0 && chunksRef.current.push(e.data);
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, {
          type: rec.mimeType || "audio/webm",
        });
        const file = new File([blob], `recording.${extFor(blob.type)}`, {
          type: blob.type,
        });
        onSet(file);
      };
      recorderRef.current = rec;
      rec.start();
      setRecording(true);
      setElapsed(0);
      timerRef.current = window.setInterval(() => {
        setElapsed((s) => {
          const next = s + 1;
          if (next >= AUDIO.maxSeconds) stopRecording();
          return next;
        });
      }, 1000);
    } catch {
      onError("Microphone permission was denied.");
    }
  }

  function stopRecording() {
    stopTimer();
    setRecording(false);
    const rec = recorderRef.current;
    if (rec && rec.state !== "inactive") rec.stop();
  }

  return (
    <div>
      <p className="mb-1 text-sm font-medium">
        Sound{" "}
        <span className="font-normal text-muted">
          (optional, ≤ {AUDIO.maxSeconds}s)
        </span>
      </p>

      {recording ? (
        <div
          role="status"
          className="flex items-center gap-3 rounded-lg border-2 border-verdict-danger bg-verdict-danger-bg px-3 py-2"
        >
          <span className="h-3 w-3 animate-pulse rounded-full bg-verdict-danger" aria-hidden="true" />
          <span className="text-sm font-medium text-verdict-danger">
            Recording… {elapsed}s / {AUDIO.maxSeconds}s
          </span>
          <button
            type="button"
            onClick={stopRecording}
            className="tap-target ml-auto rounded-lg border border-verdict-danger px-3 py-1.5 text-sm font-medium text-verdict-danger hover:bg-white"
          >
            Stop
          </button>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={startRecording}
            className="tap-target inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-medium hover:border-brand-400 hover:bg-brand-50/50"
          >
            <span aria-hidden="true" className="text-verdict-danger">
              ●
            </span>{" "}
            Record
          </button>
          <input
            ref={inputRef}
            type="file"
            accept={AUDIO.acceptAttr}
            className="sr-only"
            onChange={(e) => {
              onSet(e.target.files?.[0] ?? null);
              e.target.value = "";
            }}
          />
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="tap-target inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-medium hover:border-brand-400 hover:bg-brand-50/50"
          >
            <span aria-hidden="true" className="text-brand-700">
              ↑
            </span>{" "}
            Upload clip
          </button>
        </div>
      )}

      {audio && !recording && (
        <div className="mt-2 flex items-center gap-2">
          <audio src={previewUrl} controls className="h-9 w-full" />
          <button
            type="button"
            onClick={() => onSet(null)}
            aria-label="Remove audio"
            className="tap-target rounded-lg border border-line px-3 py-1.5 text-sm hover:bg-gray-50"
          >
            Remove
          </button>
        </div>
      )}
    </div>
  );
}

function extFor(mime: string): string {
  if (mime.includes("webm")) return "webm";
  if (mime.includes("mp4")) return "mp4";
  if (mime.includes("ogg")) return "ogg";
  if (mime.includes("mpeg")) return "mp3";
  return "webm";
}
