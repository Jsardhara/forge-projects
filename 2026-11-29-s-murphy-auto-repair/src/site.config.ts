/**
 * ============================================================================
 *  THE ONLY FILE YOU NEED TO EDIT.
 * ============================================================================
 *  Generated for: S Murphy Auto Repair
 *  Generated on:  2026-11-29 by scripts/oneshot_site.sh
 * ============================================================================
 */
import type { SiteConfig } from "./lib/site-types";

export const site: SiteConfig = {
  date: "2026-11-29",
  slug: "s-murphy-auto-repair",
  trade: "auto_repair",

  brand: {
    name: "S Murphy Auto Repair",
    monogram: "S",
  },

  seo: {
    title: "S Murphy Auto Repair | Auto Body Repair in Philadelphia, PA",
    description: "S Murphy Auto Repair offers auto body repair in Philadelphia, PA. Get in touch to book.",
    keywords: [
      "auto body repair",
      "Philadelphia, PA",
    ],
    schemaType: "AutoRepair",
  },

  contact: {
    phoneDisplay: "(215) 472-2759",
    phoneHref: "+12154722759",
    address: {
      street: "5539 Chestnut St",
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
    headline: "Auto Body Repair",
    subheadline: "Trusted auto body repair in Philadelphia, PA, delivered with precision and care.",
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
        name: "Auto Body Repair",
        description: "Professional auto body repair tailored to you, in Philadelphia, PA.",
      },
    ],
  },

  about: {
    badge: "About the Shop",
    heading: "S Murphy Auto Repair",
    paragraphs: [
      "S Murphy Auto Repair is an auto body and repair shop at 5539 Chestnut St in Philadelphia, Pennsylvania (19139).",
      "The shop is on Chestnut Street in West Philadelphia.",
    ],
    highlights: [
    ],
  },

  gallery: {
    heading: "In the Shop",
    subheading: "Recent jobs",
    items: [
      { src: "/images/placeholder-1.png", alt: "S Murphy Auto Repair — work sample 1" },
      { src: "/images/placeholder-2.png", alt: "S Murphy Auto Repair — work sample 2" },
      { src: "/images/placeholder-3.png", alt: "S Murphy Auto Repair — work sample 3" },
      { src: "/images/placeholder-4.png", alt: "S Murphy Auto Repair — work sample 4" },
      { src: "/images/placeholder-5.png", alt: "S Murphy Auto Repair — work sample 5" },
      { src: "/images/placeholder-6.png", alt: "S Murphy Auto Repair — work sample 6" },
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
    blurb: "S Murphy Auto Repair — auto body repair in Philadelphia, PA.",
    hoursNote: "Hours may vary. Call to confirm.",
  },
};

export default site;
