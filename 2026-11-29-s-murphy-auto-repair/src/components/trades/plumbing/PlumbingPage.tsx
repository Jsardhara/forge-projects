import { AlertTriangle, BadgeCheck, Clock, MapPin, Phone, Shield, Wrench } from "lucide-react";
import site from "@/site.config";
import Navbar from "@/components/Navbar";
import About from "@/components/About";
import Reviews from "@/components/Reviews";
import Contact from "@/components/Contact";
import Footer from "@/components/Footer";
import { iconFor } from "@/lib/icons";
import MapCard from "../shared/MapCard";
import Slot from "../shared/Slot";

/**
 * Plumbing: emergency first. A signal-orange band with a one-tap call sits
 * above everything, the licence/insurance panel is explicit, and a sticky call
 * bar follows the thumb on a phone.
 */
export default function PlumbingPage() {
  const { hero, services, tradeData, sections, contact } = site;
  const emergency = tradeData?.emergency;
  const areas = tradeData?.serviceAreas ?? [];

  return (
    <main className="min-h-screen pb-16 md:pb-0">
      <Navbar />

      {/* Emergency band — always present, never a claim we cannot make */}
      <section className="bg-accent text-accent-foreground">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-4 py-4 sm:flex-row sm:items-center">
          <p className="flex items-start gap-3 text-sm">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
            <span>
              <strong className="font-semibold">Burst pipe or no water?</strong>{" "}
              {emergency?.available
                ? emergency.note ?? "Call the emergency line — we answer."
                : "Emergency cover is the owner's to confirm."}
              {emergency?.hours ? ` ${emergency.hours}.` : ""}
            </span>
          </p>
          {contact.phoneHref ? (
            <a
              href={`tel:${contact.phoneHref}`}
              className="inline-flex h-10 shrink-0 items-center rounded-sm bg-accent-foreground px-5 text-sm font-bold uppercase tracking-[0.12em] text-accent transition-opacity hover:opacity-90"
            >
              <Phone className="mr-2 h-4 w-4" />
              Call now
            </a>
          ) : (
            <span className="shrink-0 rounded-sm border border-accent-foreground/40 px-4 py-2 text-xs font-semibold uppercase tracking-[0.12em]">
              Phone number pending
            </span>
          )}
        </div>
      </section>

      {/* Hero */}
      <section className="bg-primary text-primary-foreground">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 lg:grid-cols-[1.15fr_0.85fr] lg:py-24">
          <div>
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.24em] text-primary-foreground/70">
              <MapPin className="h-3.5 w-3.5" /> {hero.eyebrow}
            </p>
            <h1 className="mt-4 text-4xl font-bold leading-[1.05] text-primary-foreground md:text-5xl lg:text-6xl">
              {hero.headline.split("\n").map((line, i) => (
                <span key={`${line}-${i}`} className="block">{line}</span>
              ))}
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-primary-foreground/80">
              {hero.subheadline}
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              {contact.phoneHref ? (
                <a
                  href={`tel:${contact.phoneHref}`}
                  className="inline-flex h-12 items-center rounded-sm bg-accent px-7 text-base font-bold uppercase tracking-[0.1em] text-accent-foreground transition-opacity hover:opacity-90"
                >
                  <Phone className="mr-2 h-5 w-5" />
                  {hero.primaryCta.label}
                </a>
              ) : (
                <div className="w-full sm:w-80">
                  <Slot label="Phone number" hint="Add a number and this becomes the emergency call button." />
                </div>
              )}
              <p className="text-sm text-primary-foreground/80">
                {contact.phoneDisplay ?? "Number to be confirmed"}
              </p>
            </div>
          </div>

          <div className="rounded-sm border border-primary-foreground/20 bg-primary-foreground/5 p-6">
            <h2 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.18em] text-primary-foreground/70">
              <Clock className="h-4 w-4" /> Hours
            </h2>
            {contact.hours.length ? (
              <dl className="mt-4 divide-y divide-primary-foreground/15">
                {contact.hours.map((h) => (
                  <div key={h.days} className="flex items-baseline justify-between gap-4 py-2.5">
                    <dt className="text-sm text-primary-foreground/70">{h.days}</dt>
                    <dd className="text-sm font-semibold text-primary-foreground">{h.time}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <Slot label="Opening hours" className="mt-4" />
            )}
            <p className="mt-4 border-t border-primary-foreground/15 pt-4 text-sm text-primary-foreground/70">
              {[contact.address.street, contact.address.locality, contact.address.region]
                .filter(Boolean)
                .join(", ")}
            </p>
          </div>
        </div>
      </section>

      {/* Services */}
      <section id="services" className="scroll-mt-20 py-16 md:py-24">
        <div className="mx-auto max-w-6xl px-4">
          <div className="max-w-2xl">
            <h2 className="text-3xl text-foreground md:text-4xl">{services.heading}</h2>
            <p className="mt-3 text-lg text-muted-foreground">{services.subheading}</p>
          </div>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {services.items.map((svc) => {
              const Icon = iconFor(svc.icon);
              return (
                <div key={svc.name} className="rounded-lg border border-border bg-card p-5">
                  <span className="flex h-10 w-10 items-center justify-center rounded-md bg-primary/10 text-primary">
                    <Icon className="h-5 w-5" />
                  </span>
                  <h3 className="mt-3 text-base font-semibold text-foreground">{svc.name}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                    {svc.description}
                  </p>
                  {svc.price ? (
                    <p className="mt-3 text-sm font-semibold text-primary">{svc.price}</p>
                  ) : null}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Licence, insurance, service area, map */}
      <section className="border-y border-border bg-muted/40 py-16">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 lg:grid-cols-2">
          <div>
            <h2 className="flex items-center gap-2 text-2xl text-foreground">
              <Shield className="h-5 w-5 text-primary" /> Licensed &amp; insured
            </h2>
            <p className="mt-2 max-w-md text-sm text-muted-foreground">
              A licence number and an insurance claim come from the owner. Until
              they do, both are open items — not badges.
            </p>
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              {tradeData?.license ? (
                <div className="flex items-center gap-2 rounded-lg border border-border bg-card px-4 py-3 text-sm font-semibold text-foreground">
                  <BadgeCheck className="h-5 w-5 text-primary" /> {tradeData.license}
                </div>
              ) : (
                <Slot label="Licence number" />
              )}
              {tradeData?.insurance ? (
                <div className="flex items-center gap-2 rounded-lg border border-border bg-card px-4 py-3 text-sm font-semibold text-foreground">
                  <Shield className="h-5 w-5 text-primary" /> {tradeData.insurance}
                </div>
              ) : (
                <Slot label="Insurance" />
              )}
            </div>
            <h3 className="mt-8 flex items-center gap-2 text-lg font-semibold text-foreground">
              <MapPin className="h-4 w-4 text-primary" /> Service area
            </h3>
            {areas.length ? (
              <ul className="mt-3 flex flex-wrap gap-2">
                {areas.map((area) => (
                  <li key={area} className="rounded-full border border-border bg-card px-4 py-1.5 text-sm text-foreground">
                    {area}
                  </li>
                ))}
              </ul>
            ) : (
              <Slot label="Service area" className="mt-3" />
            )}
          </div>
          <MapCard title="Service base" />
        </div>
      </section>

      {sections.reviews && <Reviews />}
      {sections.about && <About />}
      {sections.contact && <Contact />}
      <Footer />

      {/* Thumb-reach call bar on a phone */}
      {contact.phoneHref ? (
        <a
          href={`tel:${contact.phoneHref}`}
          className="fixed inset-x-0 bottom-0 z-40 flex h-14 items-center justify-center gap-2 bg-accent text-sm font-bold uppercase tracking-[0.14em] text-accent-foreground md:hidden"
        >
          <Wrench className="h-4 w-4" /> Call {contact.phoneDisplay}
        </a>
      ) : null}
    </main>
  );
}
