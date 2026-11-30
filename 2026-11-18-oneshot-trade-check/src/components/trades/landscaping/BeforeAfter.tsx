"use client";

import { useState } from "react";
import Image from "next/image";
import type { BeforeAfterItem } from "@/lib/site-types";
import Slot from "../shared/Slot";

/**
 * Before/after pairs with a per-card toggle. Two real photos per job, nothing
 * fabricated: with no pairs supplied the section is one labelled slot.
 */
export default function BeforeAfter({ items }: { items: BeforeAfterItem[] }) {
  const [showAfter, setShowAfter] = useState<Record<number, boolean>>({});

  return (
    <section id="gallery" className="scroll-mt-20 bg-primary/5 py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-3xl text-foreground md:text-4xl">Before &amp; after</h2>
            <p className="mt-2 max-w-xl text-muted-foreground">
              Real jobs, photographed on the day. Tap a photo to switch sides.
            </p>
          </div>
          <p className="text-xs uppercase tracking-[0.18em] text-muted-foreground">
            Same yard · same week
          </p>
        </div>

        {items.length ? (
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {items.map((pair, i) => {
              const after = showAfter[i] ?? false;
              const photo = after ? pair.after : pair.before;
              return (
                <figure key={pair.before.src + pair.after.src} className="overflow-hidden rounded-[1.25rem] border border-border bg-card">
                  <button
                    type="button"
                    onClick={() => setShowAfter((prev) => ({ ...prev, [i]: !after }))}
                    className="group relative block aspect-[4/3] w-full"
                    aria-label={`Show ${after ? "before" : "after"} photo`}
                  >
                    <Image
                      src={photo.src}
                      alt={photo.alt}
                      fill
                      sizes="(max-width: 768px) 100vw, 33vw"
                      className="object-cover"
                    />
                    <span className="absolute left-3 top-3 rounded-full bg-foreground/85 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-background">
                      {after ? "After" : "Before"}
                    </span>
                    <span className="absolute bottom-3 right-3 rounded-full bg-card/90 px-3 py-1 text-[11px] font-medium text-foreground opacity-0 transition-opacity group-hover:opacity-100">
                      Tap to flip
                    </span>
                  </button>
                  {pair.caption ? (
                    <figcaption className="px-4 py-3 text-sm text-muted-foreground">
                      {pair.caption}
                    </figcaption>
                  ) : null}
                </figure>
              );
            })}
          </div>
        ) : (
          <Slot
            label="Before & after photos"
            hint="Send 3–6 pairs and each one becomes a flip card here."
            className="mt-10"
          />
        )}
      </div>
    </section>
  );
}
