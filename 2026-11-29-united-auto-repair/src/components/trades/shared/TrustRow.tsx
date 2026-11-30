import { BadgeCheck } from "lucide-react";
import site from "@/site.config";
import Slot from "./Slot";

/**
 * Trust badges (insured, background-checked, licensed). Only what the owner
 * stated appears; each missing claim is a labelled slot rather than a badge
 * that would be a lie.
 */
export default function TrustRow({ fallbackLabels }: { fallbackLabels: string[] }) {
  const have = site.tradeData?.trustBadges ?? [];
  return (
    <div className="flex flex-wrap items-stretch gap-3">
      {have.map((badge) => (
        <div
          key={badge.label}
          className="flex items-center gap-3 rounded-lg border border-border bg-card px-4 py-3"
        >
          <BadgeCheck className="h-5 w-5 shrink-0 text-primary" />
          <div>
            <p className="text-sm font-semibold text-foreground">{badge.label}</p>
            {badge.detail ? (
              <p className="text-xs text-muted-foreground">{badge.detail}</p>
            ) : null}
          </div>
        </div>
      ))}
      {fallbackLabels.map((label) => (
        <Slot
          key={label}
          label={label}
          hint="Only the owner can confirm this, so it stays a slot."
          className="min-w-48 flex-1"
        />
      ))}
    </div>
  );
}
