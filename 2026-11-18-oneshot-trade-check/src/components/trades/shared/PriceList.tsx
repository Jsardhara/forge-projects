import type { TradePrice } from "@/lib/site-types";

/**
 * Price list with dotted leaders — the shape customers of a barber, a garage
 * or a plumber actually scan. A row without a price says "price pending",
 * which is honest; a made-up number is not.
 */
export default function PriceList({
  items,
  className = "",
}: {
  items: TradePrice[];
  className?: string;
}) {
  return (
    <ul className={`divide-y divide-border ${className}`}>
      {items.map((row) => (
        <li key={row.service} className="py-4">
          <div className="flex items-baseline gap-3">
            <span className="text-base font-medium text-foreground">
              {row.service}
            </span>
            <span
              aria-hidden
              className="min-w-6 flex-1 translate-y-[-0.2rem] border-b border-dotted border-border"
            />
            <span className="whitespace-nowrap text-sm font-semibold text-primary">
              {row.price ?? "price pending"}
            </span>
          </div>
          {row.note ? (
            <p className="mt-1 text-xs text-muted-foreground">{row.note}</p>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
