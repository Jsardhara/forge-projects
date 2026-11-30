/**
 * ============================================================================
 *  THE ONLY FILE YOU NEED TO EDIT.
 * ============================================================================
 *  Generated for: Ashcroft Plumbing & Heating
 *  Generated on:  2026-11-11 by scripts/oneshot_site.sh
 *  Values marked TODO are placeholders — review them before going live.
 * ============================================================================
 */
import type { SiteConfig } from "./lib/site-types";

export const site: SiteConfig = {
  date: "2026-11-11",
  slug: "ashcroft-plumbing-heating",

  brand: {
    name: "Ashcroft Plumbing & Heating",
    monogram: "A",
  },

  seo: {
    title: "Ashcroft Plumbing & Heating | Emergency Plumbing in Doylestown, PA",
    description: "Ashcroft Plumbing & Heating offers emergency plumbing and boiler service in Doylestown, PA. Get in touch to book.",
    keywords: [
      "emergency plumbing",
      "boiler service",
      "bathroom fitting",
      "Doylestown, PA",
    ],
    schemaType: "Plumber",
  },

  contact: {
    phoneDisplay: "215-555-0188",
    phoneHref: "+12155550188",
    address: {
      locality: "Doylestown",
      region: "PA",
      country: "US",
    },
    hours: [
      { days: "Mon – Fri", time: "8:00 AM – 6:00 PM" },
      { days: "Sat", time: "9:00 AM – 1:00 PM" },
      { days: "Sun: Closed", time: "" },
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
    eyebrow: "Doylestown, PA",
    headline: "Emergency Plumbing,\nBoiler Service & Bathroom Fitting",
    subheadline: "Trusted emergency plumbing and boiler service in Doylestown, PA, delivered with precision and care.",
    primaryCta: { label: "Request Appointment", href: "#contact" },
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
    heading: "Our Services",
    subheading: "What we do, done properly",
    items: [
      {
        icon: "sparkles",
        name: "Emergency Plumbing",
        description: "Professional emergency plumbing tailored to you, in Doylestown, PA.",
      },
      {
        icon: "sparkles",
        name: "Boiler Service",
        description: "Professional boiler service tailored to you, in Doylestown, PA.",
      },
      {
        icon: "sparkles",
        name: "Bathroom Fitting",
        description: "Professional bathroom fitting tailored to you, in Doylestown, PA.",
      },
    ],
  },

  about: {
    badge: "About Us",
    heading: "Ashcroft Plumbing & Heating",
    paragraphs: [
      "Ashcroft Plumbing & Heating has looked after homes in Doylestown and the surrounding townships for three generations. We turn up when we say we will, quote before we start, and tidy up after ourselves.",
    ],
    highlights: [
      "Gas Safe registered",
      "Fixed quotes",
      "24h callout",
    ],
  },

  gallery: {
    heading: "Gallery",
    subheading: "A look at our work",
    items: [
      { src: "/images/placeholder-1.png", alt: "Ashcroft Plumbing & Heating — work sample 1" },
      { src: "/images/placeholder-2.png", alt: "Ashcroft Plumbing & Heating — work sample 2" },
      { src: "/images/placeholder-3.png", alt: "Ashcroft Plumbing & Heating — work sample 3" },
      { src: "/images/placeholder-4.png", alt: "Ashcroft Plumbing & Heating — work sample 4" },
      { src: "/images/placeholder-5.png", alt: "Ashcroft Plumbing & Heating — work sample 5" },
      { src: "/images/placeholder-6.png", alt: "Ashcroft Plumbing & Heating — work sample 6" },
    ],
    note: "Images are placeholders until real photos are supplied.",
  },

  reviews: {
    heading: "Trusted Locally",
    subheading: "",
    stats: [
    ],
  },

  contactSection: {
    heading: "Get in Touch",
    subheading: "Call, message, or use the form below",
    intro: "Call us, or send a message with your preferred date and we'll confirm availability.",
    ctaHeading: "Ready to book with Ashcroft Plumbing & Heating?",
    ctaBody: "Call or send a message to schedule your appointment.",
    ctaLabel: "Call Now",
  },

  footer: {
    blurb: "Ashcroft Plumbing & Heating — emergency plumbing and boiler service in Doylestown, PA.",
    hoursNote: "Hours may vary. Call to confirm.",
  },
};

export default site;
