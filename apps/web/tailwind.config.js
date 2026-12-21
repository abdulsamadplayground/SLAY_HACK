/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Verdict tokens — used with colour PLUS text PLUS icon (never colour alone).
        // Chosen for WCAG AA contrast on white (safety.md §3).
        verdict: {
          safe: "#15803d", // green-700
          "safe-bg": "#f0fdf4", // green-50
          check: "#b45309", // amber-700
          "check-bg": "#fffbeb", // amber-50
          danger: "#b91c1c", // red-700
          "danger-bg": "#fef2f2", // red-50
        },
        ink: "#111827",
        muted: "#4b5563",
      },
      fontFamily: {
        sans: [
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "Helvetica",
          "Arial",
          "sans-serif",
        ],
      },
      maxWidth: {
        // Mobile-first: the app shell is capped so 360px is the design target
        // even on wide screens.
        app: "28rem", // 448px
      },
    },
  },
  plugins: [],
};
