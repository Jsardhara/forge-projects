/**
 * ============================================================================
 *  THE ONLY FILE YOU NEED TO EDIT.
 * ============================================================================
 *  Generated for: Reading Rooter & Plumbing
 *  Generated on:  2026-11-15 by scripts/oneshot_site.sh
 *  Values marked TODO are placeholders — review them before going live.
 * ============================================================================
 */
import type { SiteConfig } from "./lib/site-types";

export const site: SiteConfig = {
  date: "2026-11-15",
  slug: "reading-rooter-plumbing",

  brand: {
    name: "Reading Rooter & Plumbing",
    monogram: "R",
  },

  seo: {
    title: "Reading Rooter & Plumbing | Drain Cleaning in Reading, PA",
    description: "Reading Rooter & Plumbing offers drain cleaning and water heater repair in Reading, PA. Get in touch to book.",
    keywords: [
      "drain cleaning",
      "water heater repair",
      "leak detection",
      "Reading, PA",
    ],
    schemaType: "HomeAndConstructionBusiness",
  },

  contact: {
    phoneDisplay: "(610) 555-0144",
    phoneHref: "+16105550144",
    address: {
      locality: "Reading",
      region: "PA",
      country: "US",
    },
    hours: [
      { days: "Mon – Sat", time: "By appointment" },
    ],
  },

  colors: {
    background: "#f7fafc",
    foreground: "#1e2a35",
    card: "#ffffff",
    primary: "#3f7cac",
    primaryForeground: "#ffffff",
    secondary: "#cfe3f2",
    secondaryForeground: "#1e2a35",
    muted: "#eef4f8",
    mutedForeground: "#5d7182",
    accent: "#1f4b6e",
    accentForeground: "#ffffff",
    border: "#dbe6ef",
    radius: "0.75rem",
  },

  hero: {
    eyebrow: "Reading, PA",
    headline: "Drain Cleaning,\nWater Heater Repair & Leak Detection",
    subheadline: "Trusted drain cleaning and water heater repair in Reading, PA, delivered with precision and care.",
    primaryCta: { label: "Get a Free Estimate", href: "#contact" },
    secondaryCta: { label: "View Services", href: "#services" },
  },

  sections: {
    hero: true,
    services: true,
    about: true,
    gallery: true,
    reviews: false,
    contact: true,
  },

  services: {
    heading: "What We Do",
    subheading: "Done right the first time",
    items: [
      {
        icon: "sparkles",
        name: "Drain Cleaning",
        description: "Professional drain cleaning tailored to you, in Reading, PA.",
      },
      {
        icon: "wrench",
        name: "Water Heater Repair",
        description: "Professional water heater repair tailored to you, in Reading, PA.",
      },
      {
        icon: "sparkles",
        name: "Leak Detection",
        description: "Professional leak detection tailored to you, in Reading, PA.",
      },
    ],
  },

  about: {
    badge: "About Us",
    heading: "Reading Rooter & Plumbing",
    paragraphs: [
      "Reading Rooter & Plumbing serves Reading, PA with professional drain cleaning and water heater repair.",
      "TODO: replace this paragraph with the real story — who founded the business, how long it has been running, and what makes it different.",
    ],
    highlights: [
    ],
  },

  gallery: {
    heading: "Recent Jobs",
    subheading: "Before and after",
    items: [
      { src: "/images/placeholder-1.png", alt: "Reading Rooter & Plumbing — work sample 1" },
      { src: "/images/placeholder-2.png", alt: "Reading Rooter & Plumbing — work sample 2" },
      { src: "/images/placeholder-3.png", alt: "Reading Rooter & Plumbing — work sample 3" },
      { src: "/images/placeholder-4.png", alt: "Reading Rooter & Plumbing — work sample 4" },
      { src: "/images/placeholder-5.png", alt: "Reading Rooter & Plumbing — work sample 5" },
      { src: "/images/placeholder-6.png", alt: "Reading Rooter & Plumbing — work sample 6" },
    ],
    note: "Images are placeholders until real photos are supplied.",
  },

  reviews: {
    heading: "What Homeowners Say",
    subheading: "",
    stats: [
    ],
  },

  contactSection: {
    heading: "Request an Estimate",
    subheading: "Tell us about the job and we'll call you back",
    intro: "Call us, or send a message with your preferred date and we'll confirm availability.",
    ctaHeading: "Need it fixed?",
    ctaBody: "Call or send a message to schedule your appointment.",
    ctaLabel: "Call Now",
  },

  footer: {
    blurb: "Reading Rooter & Plumbing — drain cleaning and water heater repair in Reading, PA.",
    hoursNote: "Hours may vary. Call to confirm.",
  },
};

export default site;
