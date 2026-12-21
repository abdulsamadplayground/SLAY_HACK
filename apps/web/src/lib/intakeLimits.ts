// Client-side intake limits, matched to the backend upload contract
// (services/api/fixfirst/uploads.py). When the user attaches media the intake
// is submitted as multipart/form-data to POST /api/cases, which validates,
// EXIF-strips and extracts findings. These limits catch oversize/too-many files
// before upload; the server enforces them again (and sniffs magic bytes).

export const CATEGORIES = [
  { id: "vacuum_cleaner", label: "Vacuum cleaner", icon: "🧹" },
  { id: "power_tool", label: "Power tool", icon: "🔧" },
  { id: "small_kitchen_appliance", label: "Small kitchen appliance", icon: "☕" },
] as const;

export type CategoryId = (typeof CATEGORIES)[number]["id"];

export const TEXT_MAX = 4000; // matches IntakeRequest.text max_length

export const PHOTO = {
  maxCount: 3,
  maxBytes: 8 * 1024 * 1024, // 8 MiB each (MAX_IMAGE_BYTES)
  // Server accepts JPEG/PNG only (magic-byte sniffed); match it exactly.
  accept: ["image/jpeg", "image/png"],
  acceptAttr: "image/jpeg,image/png",
};

export const AUDIO = {
  maxSeconds: 30,
  maxBytes: 10 * 1024 * 1024, // 10 MiB (MAX_AUDIO_BYTES)
  accept: ["audio/webm", "audio/mpeg", "audio/mp4", "audio/wav", "audio/ogg"],
  acceptAttr: "audio/*",
};

// Whole-payload cap for a multipart submission (MAX_TOTAL_BYTES).
export const MAX_TOTAL_BYTES = 28 * 1024 * 1024;

/** What the intake form hands to the page on submit. */
export interface IntakeSubmission {
  category: CategoryId;
  text: string;
  photos: File[];
  audio: File | null;
}

/** True when the submission carries media and must go as multipart. */
export function hasMedia(s: IntakeSubmission): boolean {
  return s.photos.length > 0 || s.audio != null;
}

export function isValidCategory(id: string): id is CategoryId {
  return CATEGORIES.some((c) => c.id === id);
}

export function prettyBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${Math.round(n / 1024)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}
