import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import site from "@/site.config";
import { bookingHref } from "@/lib/nav";

export default function Hero() {
  const { hero } = site;
  const lines = hero.headline.split("\n");

  return (
    <section className="relative overflow-hidden bg-gradient-to-br from-primary via-accent to-primary/80">
      {/* Decorative overlay */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,rgba(255,255,255,0.15),transparent_50%)]" />
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_bottom_left,rgba(255,255,255,0.1),transparent_50%)]" />

      <div className="relative mx-auto max-w-6xl px-4 py-24 text-center md:py-36">
        <p className="animate-fade-in-up mb-4 text-sm font-medium uppercase tracking-widest text-white/70">
          {hero.eyebrow}
        </p>
        <h1 className="animate-fade-in-up animate-delay-100 font-heading text-4xl font-bold text-white md:text-5xl lg:text-6xl">
          {lines.map((line, i) => (
            <span key={`${line}-${i}`}>
              {line}
              {i < lines.length - 1 && <br />}
            </span>
          ))}
        </h1>
        <p className="animate-fade-in-up animate-delay-200 mx-auto mt-6 max-w-2xl text-lg text-white/80 md:text-xl">
          {hero.subheadline}
        </p>
        <div className="animate-fade-in-up animate-delay-300 mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
          <a
            href={bookingHref()}
            className={buttonVariants({
              size: "lg",
              className:
                "bg-secondary px-8 text-base font-semibold text-secondary-foreground shadow-lg hover:bg-secondary/90",
            })}
          >
            {hero.primaryCta.label}
          </a>
          <Link
            href={hero.secondaryCta.href}
            className="inline-flex h-9 items-center justify-center rounded-md border border-white/30 bg-white/10 px-8 text-base font-medium text-white backdrop-blur-sm transition-colors hover:bg-white/20"
          >
            {hero.secondaryCta.label}
          </Link>
        </div>
      </div>

      {/* Bottom wave */}
      <div className="absolute bottom-0 left-0 right-0">
        <svg
          viewBox="0 0 1440 80"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="w-full"
        >
          <path
            d="M0 80V40C240 0 480 0 720 20C960 40 1200 60 1440 40V80H0Z"
            fill="var(--background)"
          />
        </svg>
      </div>
    </section>
  );
}
