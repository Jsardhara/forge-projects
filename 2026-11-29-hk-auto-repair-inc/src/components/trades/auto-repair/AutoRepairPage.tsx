import Link from "next/link";
import { Clock, MapPin, Shield, Truck } from "lucide-react";
import site from "@/site.config";
import Navbar from "@/components/Navbar";
import About from "@/components/About";
import Gallery from "@/components/Gallery";
import Reviews from "@/components/Reviews";
import Contact from "@/components/Contact";
import Footer from "@/components/Footer";
import { iconFor } from "@/lib/icons";
import CallButton from "../shared/CallButton";
import MapCard from "../shared/MapCard";
import PriceList from "../shared/PriceList";
import Slot from "../shared/Slot";

/**
 * Auto repair: a shop counter, not a salon. Dark graphite with safety amber,
 * square corners, prices in the first screen, hours and a tow line next to the
 * map. Everything the shop has not confirmed shows as a labelled slot.
 */
export default function AutoRepairPage() {
  const { hero, services, contact, tradeData, sections } = site;
  const rows =
    tradeData?.priceRanges?.length
      ? tradeData.priceRanges
      : services.items.map((s) => ({ service: s.name, price: s.price }));

  return (
    <main className="min-h-screen">
      <Navbar />

      {/* Hero: split, amber rule, shop panel on the right */}
      <section className="relative overflow-hidden border-b border-border bg-card">
        <div className="h-1.5 w-full bg-primary" />
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 lg:grid-cols-[1.1fr_0.9fr] lg:py-24">
          <div>
            <p className="inline-flex items-center gap-2 rounded-sm border border-border bg-background px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-primary">
              <MapPin className="h-3.5 w-3.5" />
              {hero.eyebrow}
            </p>
            <h1 className="mt-5 text-4xl font-bold uppercase leading-[1.05] tracking-tight text-foreground md:text-5xl lg:text-6xl">
              {hero.headline.split("\n").map((line, i) => (
                <span key={`${line}-${i}`} className="block">
                  {line}
                </span>
              ))}
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted-foreground">
              {hero.subheadline}
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
              <CallButton label={hero.primaryCta.label} />
              <Link
                href="#prices"
                className="inline-flex h-9 items-center justify-center rounded-sm border border-border bg-background px-6 text-base font-medium text-foreground transition-colors hover:border-primary hover:text-primary"
              >
                See prices
              </Link>
            </div>
          </div>

          <div className="rounded-sm border border-border bg-background p-6">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-primary">
              <Clock className="h-4 w-4" /> Shop hours
            </div>
            {contact.hours.length ? (
              <dl className="mt-4 divide-y divide-border">
                {contact.hours.map((h) => (
                  <div key={h.days} className="flex items-baseline justify-between gap-4 py-2.5">
                    <dt className="text-sm text-muted-foreground">{h.days}</dt>
                    <dd className="text-sm font-semibold text-foreground">{h.time}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <Slot label="Opening hours" className="mt-4" />
            )}
            <div className="mt-5 border-t border-border pt-4 text-sm text-muted-foreground">
              {[contact.address.street, contact.address.locality, contact.address.region]
                .filter(Boolean)
                .join(", ")}
            </div>
            <div className="mt-5 border-t border-border pt-4">
              {tradeData?.tow?.available ? (
                <>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                    Tow service
                  </p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {tradeData.tow.note ?? "Call the shop and we will arrange the tow."}
                  </p>
                  {tradeData.tow.href ? (
                    <a
                      href={`tel:${tradeData.tow.href}`}
                      className="mt-2 inline-flex items-center gap-2 text-sm font-semibold text-foreground underline decoration-primary decoration-2 underline-offset-4"
                    >
                      <Truck className="h-4 w-4" /> {tradeData.tow.number ?? "Call for a tow"}
                    </a>
                  ) : (
                    <Slot label="Tow number" className="mt-2" />
                  )}
                </>
              ) : (
                <Slot label="Tow service" hint="Do you tow, and on what number?" />
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Services and price ranges */}
      <section id="services" className="scroll-mt-20 py-16 md:py-24">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 lg:grid-cols-[0.8fr_1.2fr]">
          <div>
            <h2 className="text-3xl font-bold uppercase tracking-tight text-foreground md:text-4xl">
              {services.heading}
            </h2>
            <div className="mt-3 h-1 w-16 bg-primary" />
            <p className="mt-4 max-w-sm text-muted-foreground">{services.subheading}</p>
            <p className="mt-6 max-w-sm text-sm text-muted-foreground">
              Final price depends on the vehicle. Call with your year, make and
              model and we will quote the job before we start.
            </p>
          </div>
          <div id="prices" className="scroll-mt-20">
            <PriceList items={rows} />
          </div>
        </div>

        <div className="mx-auto mt-12 grid max-w-6xl gap-4 px-4 sm:grid-cols-2 lg:grid-cols-3">
          {services.items.map((svc) => {
            const Icon = iconFor(svc.icon);
            return (
              <div key={svc.name} className="rounded-sm border border-border bg-card p-5">
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-sm bg-primary/15 text-primary">
                    <Icon className="h-5 w-5" />
                  </span>
                  <h3 className="text-base font-semibold text-foreground">{svc.name}</h3>
                </div>
                <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                  {svc.description}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Map + trust */}
      <section className="border-y border-border bg-muted/40 py-16">
        <div className="mx-auto grid max-w-6xl items-start gap-8 px-4 md:grid-cols-2">
          <MapCard title="Shop location" />
          <div>
            <h2 className="flex items-center gap-2 text-xl font-semibold text-foreground">
              <Shield className="h-5 w-5 text-primary" /> Straight answers
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
              We quote before we touch the car, and we call before any extra work.
              Anything about certification or warranty is the owner&apos;s to state,
              so it is listed as an open question rather than a badge.
            </p>
            <div className="mt-5 flex flex-wrap gap-2">
              {tradeData?.license ? (
                <span className="rounded-sm border border-border bg-card px-3 py-1.5 text-xs font-semibold text-foreground">
                  {tradeData.license}
                </span>
              ) : (
                <Slot label="Certifications" className="w-full sm:w-auto" />
              )}
            </div>
          </div>
        </div>
      </section>

      {sections.reviews && <Reviews />}
      {sections.about && <About />}
      {sections.gallery && <Gallery />}
      {sections.contact && <Contact />}
      <Footer />
    </main>
  );
}
