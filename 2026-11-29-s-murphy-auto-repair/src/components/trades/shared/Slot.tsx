/**
 * A labelled slot: the visual form of "the owner has not told us this yet".
 *
 * Trade pages render one of these wherever real data is missing. They are
 * intentionally conspicuous — a preview whose gaps are invisible is how an
 * invented price or licence ends up on a customer's site.
 */
export default function Slot({
  label,
  hint = "Waiting on the owner — nothing is invented here.",
  className = "",
}: {
  label: string;
  hint?: string;
  className?: string;
}) {
  return (
    <div
      data-slot={label}
      className={`rounded-lg border-2 border-dashed border-primary/40 bg-muted/40 p-4 text-center ${className}`}
    >
      <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-primary">
        {label} — to confirm
      </p>
      <p className="mt-1 text-sm text-muted-foreground">{hint}</p>
    </div>
  );
}
