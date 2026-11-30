/**
 * ============================================================================
 *  THE ONLY FILE YOU NEED TO EDIT.
 * ============================================================================
 *  Generated for: Brows & Beauty
 *  Generated on:  2026-11-17 by scripts/oneshot_site.sh
 * ============================================================================
 */
import type { SiteConfig } from "./lib/site-types";

export const site: SiteConfig = {
  date: "2026-11-17",
  slug: "brows-beauty-deepa",

  brand: {
    name: "Brows & Beauty",
    suffix: "by Deepa",
    monogram: "B",
  },

  seo: {
    title: "Brows & Beauty by Deepa — Brow Threading in Wyomissing, PA",
    description: "Brows & Beauty by Deepa — eyebrow threading, brow tinting, facial waxing, henna brows and lash tinting in Wyomissing, Pennsylvania.",
    keywords: [
      "eyebrow threading Wyomissing",
      "brow tinting Wyomissing PA",
      "facial waxing Reading PA",
      "henna brows Reading PA",
      "threading salon Wyomissing",
    ],
    schemaType: "BeautySalon",
  },

  contact: {
    address: {
      locality: "Wyomissing",
      region: "PA",
      country: "US",
    },
    hours: [
    ],
  },

  colors: {
    background: "#fdfaf6",
    foreground: "#3a352f",
    card: "#fffdfa",
    primary: "#c98b9b",
    primaryForeground: "#fffaf7",
    secondary: "#ecd9b8",
    secondaryForeground: "#3a352f",
    muted: "#f4efe8",
    mutedForeground: "#857a6e",
    accent: "#7d3f5c",
    accentForeground: "#fffaf7",
    border: "#e8e0d5",
    radius: "0.75rem",
  },

  hero: {
    eyebrow: "Wyomissing, PA",
    headline: "Brow threading,\nwaxing & tinting",
    subheadline: "Eyebrow threading, brow tinting, facial waxing and henna brows in Wyomissing, Pennsylvania.",
    primaryCta: { label: "Book an Appointment", href: "#contact" },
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
    heading: "Services",
    subheading: "What we do",
    items: [
      {
        icon: "scissors",
        name: "Eyebrow Threading",
        description: "Brows shaped with thread for a clean, defined line.",
      },
      {
        icon: "palette",
        name: "Brow Tinting",
        description: "Colour added to brows that are sparse or light.",
      },
      {
        icon: "scissors",
        name: "Facial Threading",
        description: "Threading for the upper lip, chin and face.",
      },
      {
        icon: "flower",
        name: "Facial Waxing",
        description: "Waxing for the face, including lip, chin and cheeks.",
      },
      {
        icon: "eye",
        name: "Henna Brows",
        description: "Henna tinting for fuller-looking brows.",
      },
      {
        icon: "eye",
        name: "Lash Tint",
        description: "Lash tinting for darker lashes without mascara.",
      },
    ],
  },

  about: {
    badge: "About Deepa",
    heading: "Brows & Beauty",
    paragraphs: [
      "Brows & Beauty by Deepa is a brow and beauty studio in Wyomissing, Pennsylvania.",
      "Services include eyebrow threading, brow tinting, facial threading, facial waxing, henna brows and lash tint.",
    ],
    highlights: [
    ],
  },

  gallery: {
    heading: "Work",
    subheading: "Brows and beauty, up close",
    items: [
      { src: "/images/placeholder-1.png", alt: "Brows & Beauty — work sample 1" },
      { src: "/images/placeholder-2.png", alt: "Brows & Beauty — work sample 2" },
      { src: "/images/placeholder-3.png", alt: "Brows & Beauty — work sample 3" },
      { src: "/images/placeholder-4.png", alt: "Brows & Beauty — work sample 4" },
      { src: "/images/placeholder-5.png", alt: "Brows & Beauty — work sample 5" },
      { src: "/images/placeholder-6.png", alt: "Brows & Beauty — work sample 6" },
    ],
    note: "Photos of real work go here — these frames stay empty until Deepa sends them.",
  },

  reviews: {
    heading: "What Clients Say",
    subheading: "",
    stats: [
    ],
  },

  contactSection: {
    heading: "Book Your Visit",
    subheading: "How to book",
    intro: "Appointments are booked directly with Brows & Beauty.",
    ctaHeading: "Ready to book with Brows & Beauty?",
    ctaBody: "Booking details are being added.",
    ctaLabel: "Book Your Visit",
  },

  footer: {
    blurb: "Brows & Beauty — eyebrow threading and brow tinting in Wyomissing, PA.",
    hoursNote: "Appointments are arranged directly with Deepa.",
  },
};

export default site;
