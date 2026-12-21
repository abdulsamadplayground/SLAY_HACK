/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // --- Brand: a calm, trustworthy deep teal (50–900 ramp) ---
        brand: {
          50: "#f0fdfa",
          100: "#ccfbf1",
          200: "#99f6e4",
          300: "#5eead4",
          400: "#2dd4bf",
          500: "#14b8a6",
          600: "#0d9488",
          700: "#0f766e", // primary (AA on white, white text AA on it)
          800: "#115e59",
          900: "#134e4a",
        },
        // --- Verdict tokens — colour PLUS text PLUS icon, never colour alone
        // (safety.md §3). Shades chosen for WCAG AA on white. ---
        verdict: {
          safe: "#15803d", // green-700
          "safe-bg": "#f0fdf4",
          check: "#b45309", // amber-700
          "check-bg": "#fffbeb",
          danger: "#b91c1c", // red-700
          "danger-bg": "#fef2f2",
        },
        // --- Outcome status palette (validated, colourblind-safe). Each class
        // also carries an icon + text label; bar text stays in ink. ---
        outcome: {
          fixed: "#008a17",
          "fixed-bg": "#e6f4e9",
          repairable: "#f2a600",
          "repairable-bg": "#fdf3e0",
          eol: "#ec4647",
          "eol-bg": "#fdeaea",
        },
        ink: "#111827",
        muted: "#4b5563",
        line: "#e5e7eb",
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
      fontSize: {
        // Type scale: 12 / 14 / 16 / 20 / 24 / 32 / 40
        xs: ["0.75rem", { lineHeight: "1rem" }],
        sm: ["0.875rem", { lineHeight: "1.375rem" }],
        base: ["1rem", { lineHeight: "1.6rem" }],
        lg: ["1.25rem", { lineHeight: "1.75rem" }],
        xl: ["1.5rem", { lineHeight: "2rem" }],
        "2xl": ["2rem", { lineHeight: "2.375rem" }],
        "3xl": ["2.5rem", { lineHeight: "2.75rem" }],
      },
      borderRadius: {
        xl: "0.875rem",
        "2xl": "1.25rem",
      },
      boxShadow: {
        // Soft elevation instead of heavy borders.
        card: "0 1px 2px rgba(16,24,40,0.04), 0 1px 3px rgba(16,24,40,0.08)",
        lift: "0 4px 12px rgba(16,24,40,0.08), 0 2px 4px rgba(16,24,40,0.04)",
        header: "0 1px 0 rgba(16,24,40,0.06)",
      },
      maxWidth: {
        // Mobile column cap (360px design target holds everywhere);
        // wider content widths kick in at md+.
        app: "28rem", // 448px
        content: "64rem", // 1024px (max-w-5xl-ish)
      },
      keyframes: {
        "fade-in": {
          from: { opacity: "0", transform: "translateY(4px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "fade-in": "fade-in 0.2s ease-out",
      },
    },
  },
  plugins: [],
};
