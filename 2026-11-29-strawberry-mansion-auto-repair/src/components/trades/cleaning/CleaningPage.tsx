import Link from "next/link";
import { CheckCircle2, Sparkles } from "lucide-react";
import site from "@/site.config";
import Navbar from "@/components/Navbar";
import About from "@/components/About";
import Reviews from "@/components/Reviews";
import Contact from "@/components/Contact";
import Footer from "@/components/Footer";
import CallButton from "../shared/CallButton";
import TrustRow from "../shared/TrustRow";
import Slot from "../shared/Slot";
import QuoteForm from "./QuoteForm";

/**
 * Cleaning: airy, bright, package-led. Three package cards, the checklist of
 * what is actually done, then proof (insurance, checks) — which stays a slot
 * until the owner states it.
 */
export default function CleaningPage() {
  const { hero, services, tradeData, sections, contact } = site;
  const packages = tradeData?.packages ?? [];
  const checklist = tradeData?.checklist ?? [];

  return (
    <main className="min-h-screen">
      <Navbar />

      <section className="relative overflow-hidden bg-gradient-to-b from-secondary/50 to-background">
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-16 lg:grid-cols-[1.1fr_0.9fr] lg:py-24">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full bg-card px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-primary shadow-sm">
              <Sparkles className="h-3.5 w-3.5" /> {hero.eyebrow}
            </p>
            <h1 className="mt-6 text-4xl leading-[1.08] text-foreground md:text-5xl lg:text-6xl">
              {hero.headline.split("\n").map((line, i) => (
                <span key={`${line}-${i}`} className="block">{line}</span>
              ))}
            </h1>
            <p className="mt-5 max-w-lg text-lg leading-relaxed text-muted-foreground">
              {hero.subheadline}
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link
                href="#quote"
                className="inline-flex h-11 items-center justify-center rounded-full bg-primary px-7 text-base font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
              >
                {hero.primaryCta.label}
              </Link>
              <CallButton label="Call us" outline />
            </div>
            <p className="mt-6 text-sm text-muted-foreground">
              {contact.hours.length
                ? contact.hours.map((h) => `${h.days}: ${h.time}`).join(" · ")
                : "Hours to be confirmed with the owner."}
            </p>
          </div>

          <div className="rounded-[1.5rem] border border-border bg-card p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-foreground">What every clean covers</h2>
            {checklist.length ? (
              <ul className="mt-4 space-y-2.5">
                {checklist.slice(0, 5).map((item) => (
                  <li key={item} className="flex items-start gap-2.5 text-sm text-muted-foreground">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                    {item}
                  </li>
                ))}
              </ul>
            ) : (
              <Slot label="Cleaning checklist" className="mt-4" />
            )}
            {checklist.length > 5 ? (
              <p className="mt-4 text-xs text-muted-foreground">
                + {checklist.length - 5} more in the full checklist below
              </p>
            ) : null}
          </div>
        </div>
      </section>

      {/* Packages */}
      <section id="services" className="scroll-mt-20 py-16 md:py-24">
        <div className="mx-auto max-w-6xl px-4">
          <div className="max-w-2xl">
            <h2 className="text-3xl text-foreground md:text-4xl">{services.heading}</h2>
            <p className="mt-3 text-lg text-muted-foreground">{services.subheading}</p>
          </div>

          {packages.length ? (
            <div className="mt-10 grid gap-5 md:grid-cols-3">
              {packages.map((pkg) => (
                <div
                  key={pkg.name}
                  className={`flex flex-col rounded-[1.25rem] border p-6 ${
                    pkg.featured
                      ? "border-primary bg-card shadow-lg ring-2 ring-primary/20"
                      : "border-border bg-card"
                  }`}
                >
                  {pkg.featured ? (
                    <span className="mb-3 inline-flex w-fit rounded-full bg-primary/10 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.18em] text-primary">
                      Most booked
                    </span>
                  ) : null}
                  <h3 className="text-xl font-semibold text-foreground">{pkg.name}</h3>
                  <p className="mt-2 text-3xl font-bold text-foreground">
                    {pkg.price ?? <span className="text-base font-medium text-muted-foreground">price on quote</span>}
                  </p>
                  <ul className="mt-5 flex-1 space-y-2 text-sm text-muted-foreground">
                    {pkg.includes.map((item) => (
                      <li key={item} className="flex items-start gap-2">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                        {item}
                      </li>
                    ))}
                  </ul>
                  <Link
                    href="#quote"
                    className="mt-6 inline-flex h-10 items-center justify-center rounded-full bg-secondary px-5 text-sm font-semibold text-secondary-foreground transition-colors hover:bg-secondary/80"
                  >
                    Ask about this package
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-10 grid gap-4 md:grid-cols-3">
              {["Standard clean", "Deep clean", "Move-in / move-out"].map((name) => (
                <Slot key={name} label={name} hint="Package and price from the owner." />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Checklist + proof */}
      <section className="border-y border-border bg-muted/40 py-16">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 lg:grid-cols-2">
          <div>
            <h2 className="text-2xl text-foreground">The full checklist</h2>
            {checklist.length ? (
              <ul className="mt-5 grid gap-2 text-sm text-muted-foreground sm:grid-cols-2">
                {checklist.map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                    {item}
                  </li>
                ))}
              </ul>
            ) : (
              <Slot label="Cleaning checklist" className="mt-5" />
            )}
          </div>
          <div>
            <h2 className="text-2xl text-foreground">Why homeowners trust us</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Insurance, checks and supplies are claims only the owner can make —
              so they stay open until confirmed.
            </p>
            <div className="mt-5">
              <TrustRow fallbackLabels={["Insured", "Background-checked", "Supplies included"]} />
            </div>
          </div>
        </div>
      </section>

      {sections.reviews && <Reviews />}
      {sections.about && <About />}
      {!contact.formspreeId && <QuoteForm />}
      {sections.contact && <Contact />}
      <Footer />
    </main>
  );
}
