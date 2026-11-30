import Link from "next/link";
import Image from "next/image";
import { CalendarDays, Clock, Scissors } from "lucide-react";
import site from "@/site.config";
import Navbar from "@/components/Navbar";
import About from "@/components/About";
import Reviews from "@/components/Reviews";
import Contact from "@/components/Contact";
import Footer from "@/components/Footer";
import CallButton from "../shared/CallButton";
import PriceList from "../shared/PriceList";
import Slot from "../shared/Slot";
import { bookingHref } from "@/lib/nav";

/**
 * Barbers: booking first. The hero is a booking band, the menu is a price
 * list you can read from the door, and walk-in hours sit under it. Near-black,
 * brass and oxblood; condensed type; hairline corners.
 */
export default function BarberPage() {
  const { hero, services, tradeData, sections, contact } = site;
  const menu =
    tradeData?.priceRanges?.length
      ? tradeData.priceRanges
      : services.items.map((s) => ({ service: s.name, price: s.price }));
  const book = bookingHref();
  const gallery = site.gallery.items;

  return (
    <main className="min-h-screen">
      <Navbar />

      {/* Booking-first hero */}
      <section className="border-b border-border bg-card">
        <div className="mx-auto max-w-6xl px-4 py-16 md:py-24">
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.3em] text-primary">
            <Scissors className="h-3.5 w-3.5" /> {hero.eyebrow}
          </p>
          <h1 className="mt-3 text-5xl leading-[0.95] tracking-wide text-foreground md:text-7xl">
            {hero.headline.replace("\n", " ")}
          </h1>
          <div className="mt-6 grid gap-8 md:grid-cols-[1.2fr_0.8fr] md:items-end">
            <p className="max-w-xl text-lg leading-relaxed text-muted-foreground">
              {hero.subheadline}
            </p>
            <div className="rounded-sm border border-primary/40 bg-primary/10 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-primary">
                Booking
              </p>
              <a
                href={book}
                className="mt-3 flex h-12 w-full items-center justify-center rounded-sm bg-primary text-base font-bold uppercase tracking-[0.15em] text-primary-foreground transition-colors hover:bg-primary/90"
              >
                {hero.primaryCta.label}
              </a>
              <p className="mt-3 text-center text-xs text-muted-foreground">
                {tradeData?.bookingNote ?? "Call the shop and we will find you a chair."}
              </p>
              {!tradeData?.walkInNote ? (
                <Slot label="Walk-in policy" className="mt-3" />
              ) : (
                <p className="mt-3 flex items-start gap-2 border-t border-primary/20 pt-3 text-xs text-muted-foreground">
                  <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />
                  {tradeData.walkInNote}
                </p>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Cut menu */}
      <section id="services" className="scroll-mt-20 py-16 md:py-24">
        <div className="mx-auto grid max-w-6xl gap-12 px-4 lg:grid-cols-[0.9fr_1.1fr]">
          <div>
            <h2 className="text-4xl tracking-wide text-foreground md:text-5xl">
              {services.heading}
            </h2>
            <div className="mt-3 h-px w-24 bg-primary" />
            <p className="mt-4 max-w-sm text-muted-foreground">{services.subheading}</p>
            <div className="mt-8">
              <CallButton label="Call the shop" outline />
            </div>
          </div>
          <div>
            <PriceList items={menu} />
            <div className="mt-8 grid gap-3 sm:grid-cols-2">
              {contact.hours.map((h) => (
                <div key={h.days} className="rounded-sm border border-border bg-muted/40 px-4 py-3">
                  <p className="text-xs uppercase tracking-[0.18em] text-muted-foreground">
                    {h.days}
                  </p>
                  <p className="mt-1 text-sm font-semibold text-foreground">{h.time}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Gallery strip */}
      {sections.gallery && gallery.length ? (
        <section id="gallery" className="scroll-mt-20 border-y border-border bg-muted/30 py-16">
          <div className="mx-auto max-w-6xl px-4">
            <div className="flex items-end justify-between gap-4">
              <h2 className="text-3xl tracking-wide text-foreground md:text-4xl">
                {site.gallery.heading}
              </h2>
              <p className="hidden text-xs uppercase tracking-[0.18em] text-muted-foreground sm:block">
                Straight from the chair
              </p>
            </div>
            <div className="mt-8 flex gap-4 overflow-x-auto pb-2">
              {gallery.map((item) => (
                <div key={item.src} className="relative aspect-[4/5] w-52 shrink-0 overflow-hidden rounded-sm bg-muted">
                  <Image src={item.src} alt={item.alt} fill sizes="208px" className="object-cover" />
                </div>
              ))}
            </div>
            <p className="mt-4 text-xs text-muted-foreground">{site.gallery.note}</p>
          </div>
        </section>
      ) : null}

      {/* Walk-in band */}
      <section className="bg-primary/10 py-12">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-4 md:flex-row md:items-center">
          <div>
            <h2 className="flex items-center gap-2 text-2xl text-foreground">
              <CalendarDays className="h-5 w-5 text-primary" /> Walk-ins
            </h2>
            <p className="mt-2 max-w-xl text-sm text-muted-foreground">
              {tradeData?.walkInNote ??
                "Walk-in hours are the owner's to state — until then the shop answers the phone."}
            </p>
          </div>
          <Link
            href="#contact"
            className="inline-flex h-10 items-center rounded-sm border border-primary px-5 text-sm font-semibold uppercase tracking-[0.14em] text-primary transition-colors hover:bg-primary hover:text-primary-foreground"
          >
            Ask about a slot
          </Link>
        </div>
      </section>

      {sections.reviews && <Reviews />}
      {sections.about && <About />}
      {sections.contact && <Contact />}
      <Footer />
    </main>
  );
}
