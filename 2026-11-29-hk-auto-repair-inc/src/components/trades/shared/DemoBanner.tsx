import site from "@/site.config";

/**
 * Fixed strip on every demo build. A demo is allowed to carry fake prices and
 * a 000 phone number only because it says so, in the page itself, at the top.
 */
export default function DemoBanner() {
  if (!site.demo) return null;
  return (
    <div className="bg-foreground px-4 py-2 text-center text-[11px] font-semibold uppercase tracking-[0.2em] text-background">
      DEMO build — placeholder details, not a real business. Every number, price
      and photo must be replaced.
    </div>
  );
}
