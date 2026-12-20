import Section from "./Section.tsx";

/** Honest limitations, near the end of the report (ui-guidelines §3). */
export default function Limitations({ items }: { items: string[] }) {
  if (items.length === 0) return null;
  return (
    <Section title="Limitations">
      <ul className="list-disc space-y-1 pl-5 text-sm text-muted">
        {items.map((t, i) => (
          <li key={i}>{t}</li>
        ))}
      </ul>
    </Section>
  );
}
