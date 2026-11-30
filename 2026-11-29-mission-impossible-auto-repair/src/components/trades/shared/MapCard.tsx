import { MapPin } from "lucide-react";
import site from "@/site.config";

/**
 * Address card with a real embed when the owner supplied mapEmbedUrl, and a
 * drawn placeholder (grid + pin + address) when they did not. No invented
 * coordinates, no stock map of someone else's town.
 */
export default function MapCard({ title = "Find us" }: { title?: string }) {
  const { contact, tradeData, brand } = site;
  const place = [
    contact.address.street,
    contact.address.locality,
    contact.address.region,
  ]
    .filter(Boolean)
    .join(", ");

  return (
    <div className="overflow-hidden rounded-lg border border-border bg-card">
      {tradeData?.mapEmbedUrl ? (
        <iframe
          title={`Map to ${brand.name}`}
          src={tradeData.mapEmbedUrl}
          className="h-56 w-full"
          loading="lazy"
          referrerPolicy="no-referrer-when-downgrade"
        />
      ) : (
        <div className="relative h-56 w-full bg-muted">
          <div className="absolute inset-0 opacity-60 [background-image:linear-gradient(to_right,var(--border)_1px,transparent_1px),linear-gradient(to_bottom,var(--border)_1px,transparent_1px)] [background-size:28px_28px]" />
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 px-6 text-center">
            <span className="flex h-10 w-10 items-center justify-center rounded-full bg-primary text-primary-foreground">
              <MapPin className="h-5 w-5" />
            </span>
            <p className="text-sm font-medium text-foreground">
              {place || "Address pending"}
            </p>
            <p className="max-w-64 text-xs text-muted-foreground">
              Map placeholder — add a Google Maps embed and it appears here.
            </p>
          </div>
        </div>
      )}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border px-4 py-3">
        <p className="text-sm font-semibold text-foreground">{title}</p>
        <p className="text-xs text-muted-foreground">{place}</p>
      </div>
    </div>
  );
}
