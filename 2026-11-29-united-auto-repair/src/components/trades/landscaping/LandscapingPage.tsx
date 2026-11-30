import Link from "next/link";
import { Leaf, MapPin, Quote, Sun } from "lucide-react";
import site from "@/site.config";
import Navbar from "@/components/Navbar";
import About from "@/components/About";
import Reviews from "@/components/Reviews";
import Contact from "@/components/Contact";
import Footer from "@/components/Footer";
import { iconFor } from "@/lib/icons";
import BeforeAfter from "./BeforeAfter";
import Slot from "../shared/Slot";

/**
 * Landscaping: organic, editorial. Big rounded hero with a photographic band,
 * before/after pairs as the second thing you see, service areas and the
 * seasonal calendar under it. Serif headings, deep foliage green, cream.
 */
export default function LandscapingPage() {
  const { hero, services, tradeData, sections } = site;
  const areas = tradeData?.serviceAreas ?? [];
  const seasons = tradeData?.seasonal ?? [];

  return (
    <main className="min-h-screen">
      <Navbar />

      <section className="relative overflow-hidden">
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 pt-14 pb-16 lg:grid-cols-[1.05fr_0.95fr] lg:pt-20">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full bg-secondary px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-secondary-foreground">
              <Leaf className="h-3.5 w-3.5" /> {hero.eyebrow}
            </p>
            <h1 className="mt-6 text-4xl leading-[1.05] text-foreground md:text-5xl lg:text-6xl">
              {hero.headline.split("\n").map((line, i) => (
                <span key={`${line}-${i}`} className="block">
                  {line}
                </span>
              ))}
            </h1>
            <p className="mt-5 max-w-lg text-lg leading-relaxed text-muted-foreground">
              {hero.subheadline}
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link
                href="#contact"
                className="inline-flex h-11 items-center justify-center rounded-full bg-primary px-7 text-base font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
              >
                {hero.primaryCta.label}
              </Link>
              <Link
                href="#gallery"
                className="inline-flex h-11 items-center justify-center rounded-full border border-border bg-card px-7 text-base font-medium text-foreground transition-colors hover:border-primary hover:text-primary"
              >
                See our work
              </Link>
            </div>
            <dl className="mt-10 flex flex-wrap gap-x-10 gap-y-4">
              <div>
                <dt className="text-xs uppercase tracking-[0.18em] text-muted-foreground">
                  Residential
                </dt>
                <dd className="text-sm font-semibold text-foreground">Weekly & seasonal</dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-[0.18em] text-muted-foreground">
                  Design & install
                </dt>
                <dd className="text-sm font-semibold text-foreground">Beds, patios, turf</dd>
              </div>
            </dl>
          </div>

          {/* Photographic band: real photo when supplied, otherwise a planted slot */}
          <div className="relative">
            <div className="absolute -inset-3 rounded-[2rem] bg-secondary/60" aria-hidden />
            <div className="relative flex aspect-[4/5] flex-col items-center justify-center gap-3 rounded-[1.5rem] border border-border bg-card p-8 text-center">
              <Sun className="h-10 w-10 text-primary/60" />
              <p className="text-sm font-semibold text-foreground">Your best yard photo here</p>
              <p className="max-w-56 text-xs text-muted-foreground">
                Send one finished job and this becomes the first thing a
                neighbour sees.
              </p>
            </div>
          </div>
        </div>
      </section>

      <BeforeAfter items={tradeData?.beforeAfter ?? []} />

      <section id="services" className="scroll-mt-20 py-16 md:py-24">
        <div className="mx-auto max-w-6xl px-4">
          <div className="max-w-2xl">
            <h2 className="text-3xl text-foreground md:text-4xl">{services.heading}</h2>
            <p className="mt-3 text-lg text-muted-foreground">{services.subheading}</p>
          </div>
          <div className="mt-10 grid gap-4 md:grid-cols-2">
            {services.items.map((svc) => {
              const Icon = iconFor(svc.icon);
              return (
                <div
                  key={svc.name}
                  className="flex gap-4 rounded-[1.25rem] border border-border bg-card p-6"
                >
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
                    <Icon className="h-5 w-5" />
                  </span>
                  <div>
                    <h3 className="text-lg font-semibold text-foreground">{svc.name}</h3>
                    <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                      {svc.description}
                    </p>
                    {svc.price ? (
                      <p className="mt-2 text-sm font-semibold text-primary">{svc.price}</p>
                    ) : null}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <section className="border-y border-border bg-muted/50 py-16">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 lg:grid-cols-2">
          <div>
            <h2 className="flex items-center gap-2 text-2xl text-foreground">
              <MapPin className="h-5 w-5 text-primary" /> Service area
            </h2>
            {areas.length ? (
              <ul className="mt-4 flex flex-wrap gap-2">
                {areas.map((area) => (
                  <li
                    key={area}
                    className="rounded-full border border-border bg-card px-4 py-2 text-sm text-foreground"
                  >
                    {area}
                  </li>
                ))}
              </ul>
            ) : (
              <Slot label="Service area" className="mt-4" />
            )}
            <p className="mt-4 max-w-md text-sm text-muted-foreground">
              Not sure whether we reach you? Send your town and we will say yes or
              no honestly.
            </p>
          </div>
          <div>
            <h2 className="flex items-center gap-2 text-2xl text-foreground">
              <Quote className="h-5 w-5 text-primary" /> Through the year
            </h2>
            {seasons.length ? (
              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                {seasons.map((season) => (
                  <div key={season.season} className="rounded-2xl border border-border bg-card p-4">
                    <p className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                      {season.season}
                    </p>
                    <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
                      {season.items.map((item) => (
                        <li key={item}>• {item}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            ) : (
              <Slot label="Seasonal services" className="mt-4" />
            )}
          </div>
        </div>
      </section>

      {sections.reviews && <Reviews />}
      {sections.about && <About />}

      {sections.contact && <Contact />}
      <Footer />
    </main>
  );
}
