// Client-side intake limits. Photo/audio capture is validated here so the UI is
// ready for server-side extraction (S8). Today the backend (POST /api/cases)
// accepts text + already-extracted flags only; raw media is NOT uploaded yet, so
// these limits guard the local capture UX and will match the media endpoint's
// limits when S8 lands.

export const CATEGORIES = [
  { id: "vacuum_cleaner", label: "Vacuum cleaner", icon: "🧹" },
  { id: "power_tool", label: "Power tool", icon: "🔧" },
  { id: "small_kitchen_appliance", label: "Small kitchen appliance", icon: "☕" },
] as const;

export type CategoryId = (typeof CATEGORIES)[number]["id"];

export const TEXT_MAX = 4000; // matches IntakeRequest.text max_length

export const PHOTO = {
  maxCount: 3,
  maxBytes: 8 * 1024 * 1024, // 8 MB each
  accept: ["image/jpeg", "image/png", "image/webp", "image/heic"],
  acceptAttr: "image/jpeg,image/png,image/webp,image/heic",
};

export const AUDIO = {
  maxSeconds: 30,
  maxBytes: 10 * 1024 * 1024, // 10 MB
  accept: ["audio/webm", "audio/mpeg", "audio/mp4", "audio/wav", "audio/ogg"],
  acceptAttr: "audio/*",
};

export function isValidCategory(id: string): id is CategoryId {
  return CATEGORIES.some((c) => c.id === id);
}

export function prettyBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${Math.round(n / 1024)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}
