import type { ButtonHTMLAttributes, ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost";
type Size = "md" | "lg";

const BASE =
  "tap-target inline-flex items-center justify-center gap-2 rounded-xl font-semibold " +
  "transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 " +
  "focus-visible:outline-brand-600 disabled:cursor-not-allowed disabled:opacity-60";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-brand-700 text-white hover:bg-brand-800 active:bg-brand-900",
  secondary:
    "border border-brand-200 bg-white text-brand-800 hover:bg-brand-50 active:bg-brand-100",
  ghost: "text-brand-800 hover:bg-brand-50 active:bg-brand-100",
};

const SIZES: Record<Size, string> = {
  md: "px-4 py-2.5 text-sm",
  lg: "px-5 py-3 text-base",
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  /** Visible text shown while `loading` (defaults to children). */
  loadingText?: string;
  block?: boolean;
  children: ReactNode;
}

/** Shared button primitive: primary / secondary / ghost, with loading state. */
export default function Button({
  variant = "primary",
  size = "md",
  loading = false,
  loadingText,
  block = false,
  disabled,
  className = "",
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type="button"
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`${BASE} ${VARIANTS[variant]} ${SIZES[size]} ${
        block ? "w-full" : ""
      } ${className}`}
      {...rest}
    >
      {loading && (
        <span
          className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-current border-t-transparent"
          aria-hidden="true"
        />
      )}
      <span>{loading ? (loadingText ?? children) : children}</span>
    </button>
  );
}
