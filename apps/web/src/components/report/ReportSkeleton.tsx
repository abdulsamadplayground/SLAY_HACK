/** Skeleton loader shown while a report is being prepared (skeletons over
 * spinners on slow pipelines, ui-guidelines §11). Decorative — hidden from the
 * accessibility tree; a visible status message carries the announcement. */
export default function ReportSkeleton() {
  return (
    <div className="space-y-6">
      <p role="status" className="text-sm text-muted">
        Preparing your diagnosis…
      </p>
      <div aria-hidden="true" className="animate-pulse space-y-6">
        <div className="h-24 rounded-lg bg-gray-200" />
        <div className="space-y-2">
          <div className="h-4 w-1/2 rounded bg-gray-200" />
          <div className="h-3 rounded bg-gray-200" />
          <div className="h-3 rounded bg-gray-200" />
          <div className="h-3 w-5/6 rounded bg-gray-200" />
        </div>
        <div className="h-40 rounded-lg bg-gray-200" />
      </div>
    </div>
  );
}
