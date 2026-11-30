import { Card, CardContent } from "@/components/ui/card";
import SectionHeading from "@/components/SectionHeading";
import { iconFor } from "@/lib/icons";
import site from "@/site.config";
import Slot from "@/components/trades/shared/Slot";

export default function Reviews() {
  const { reviews } = site;

  return (
    <section id="reviews" className="bg-muted/50 py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4">
        <SectionHeading title={reviews.heading} subtitle={reviews.subheading} />

        {/* Social proof stats */}
        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {reviews.stats.map((stat) => {
            const Icon = iconFor(stat.icon);
            return (
              <Card key={stat.label} className="border-border text-center">
                <CardContent className="p-6">
                  <Icon className="mx-auto h-8 w-8 text-primary" />
                  <p className="mt-3 text-3xl font-bold text-foreground">
                    {stat.value}
                  </p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {stat.label}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* No numbers and no link means nothing true to show. A quote would be
            fabricated, so the section says what it is waiting for. */}
        {reviews.stats.length === 0 && (
          <div className="mt-10 mx-auto max-w-2xl">
            <Slot
              label="Reviews link"
              hint="Real reviews only — send your Google or Facebook link and it appears here."
            />
          </div>
        )}

        {reviews.cta && (
          <div className="mt-10 text-center">
            <a
              href={reviews.cta.href}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
            >
              {reviews.cta.label}
            </a>
          </div>
        )}
      </div>
    </section>
  );
}
