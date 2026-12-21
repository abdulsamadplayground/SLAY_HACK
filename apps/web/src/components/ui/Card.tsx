import type { ReactNode } from "react";

/** A content surface with consistent radius, border and soft elevation. */
export default function Card({
  as: Tag = "div",
  className = "",
  children,
  ...rest
}: {
  as?: "div" | "section" | "article" | "li" | "ul" | "ol";
  className?: string;
  children: ReactNode;
} & Record<string, unknown>) {
  return (
    <Tag className={`card p-4 sm:p-5 ${className}`} {...rest}>
      {children}
    </Tag>
  );
}
