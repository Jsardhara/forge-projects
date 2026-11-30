/**
 * ============================================================================
 *  THE ONLY FILE YOU NEED TO EDIT.
 * ============================================================================
 *  Generated for: HK Auto Repair Inc
 *  Generated on:  2026-11-29 by scripts/oneshot_site.sh
 * ============================================================================
 */
import type { SiteConfig } from "./lib/site-types";

export const site: SiteConfig = {
  date: "2026-11-29",
  slug: "hk-auto-repair-inc",
  trade: "auto_repair",

  brand: {
    name: "HK Auto Repair Inc",
    monogram: "H",
  },

  seo: {
    title: "HK Auto Repair Inc | Auto Repair in Philadelphia, PA",
    description: "HK Auto Repair Inc offers auto repair in Philadelphia, PA. Get in touch to book.",
    keywords: [
      "auto repair",
      "Philadelphia, PA",
    ],
    schemaType: "AutoRepair",
  },

  contact: {
    phoneDisplay: "(484) 557-0571",
    phoneHref: "+14845570571",
    address: {
      street: "501 N 31st St",
      locality: "Philadelphia",
      region: "PA",
      country: "US",
    },
    hours: [
    ],
  },

  colors: {
    background: "#121416",
    foreground: "#f3f4f6",
    card: "#1a1d21",
    primary: "#f6a01a",
    primaryForeground: "#17181a",
    secondary: "#2b3037",
    secondaryForeground: "#f4f5f7",
    muted: "#1c2025",
    mutedForeground: "#9aa3ae",
    accent: "#e8552f",
    accentForeground: "#ffffff",
    border: "#2c3138",
    radius: "0.25rem",
  },

  hero: {
    eyebrow: "Philadelphia, PA",
    headline: "Auto Repair",
    subheadline: "Trusted auto repair in Philadelphia, PA, delivered with precision and care.",
    primaryCta: { label: "Call the Shop", href: "#contact" },
    secondaryCta: { label: "View Services", href: "#services" },
  },

  sections: {
    hero: true,
    services: true,
    about: true,
    gallery: false,
    reviews: true,
    contact: true,
  },

  services: {
    heading: "Services & Price Ranges",
    subheading: "The job, the price range, no surprises at the counter",
    items: [
      {
        icon: "wrench",
        name: "Auto Repair",
        description: "Professional auto repair tailored to you, in Philadelphia, PA.",
      },
    ],
  },

  about: {
    badge: "About the Shop",
    heading: "HK Auto Repair Inc",
    paragraphs: [
      "HK Auto Repair Inc is an auto repair shop at 501 N 31st St in Philadelphia, Pennsylvania (19104).",
    ],
    highlights: [
    ],
  },

  gallery: {
    heading: "In the Shop",
    subheading: "Recent jobs",
    items: [
      { src: "/images/placeholder-1.png", alt: "HK Auto Repair Inc — work sample 1" },
      { src: "/images/placeholder-2.png", alt: "HK Auto Repair Inc — work sample 2" },
      { src: "/images/placeholder-3.png", alt: "HK Auto Repair Inc — work sample 3" },
      { src: "/images/placeholder-4.png", alt: "HK Auto Repair Inc — work sample 4" },
      { src: "/images/placeholder-5.png", alt: "HK Auto Repair Inc — work sample 5" },
      { src: "/images/placeholder-6.png", alt: "HK Auto Repair Inc — work sample 6" },
    ],
    note: "Images are placeholders until real photos are supplied.",
  },

  reviews: {
    heading: "What Drivers Say",
    subheading: "",
    stats: [
    ],
  },

  contactSection: {
    heading: "Book Your Car In",
    subheading: "Call with your year, make and model",
    intro: "Call us, or send a message with your preferred date and we'll confirm availability.",
    ctaHeading: "Car trouble today?",
    ctaBody: "Call or send a message to schedule your appointment.",
    ctaLabel: "Call Now",
  },

  footer: {
    blurb: "HK Auto Repair Inc — auto repair in Philadelphia, PA.",
    hoursNote: "Hours may vary. Call to confirm.",
  },
};

export default site;
