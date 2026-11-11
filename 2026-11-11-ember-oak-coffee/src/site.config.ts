/**
 * ============================================================================
 *  THE ONLY FILE YOU NEED TO EDIT.
 * ============================================================================
 *  Generated for: Ember & Oak Coffee
 *  Generated on:  2026-11-11 by scripts/oneshot_site.sh
 *  Values marked TODO are placeholders — review them before going live.
 * ============================================================================
 */
import type { SiteConfig } from "./lib/site-types";

export const site: SiteConfig = {
  date: "2026-11-11",
  slug: "ember-oak-coffee",

  brand: {
    name: "Ember & Oak Coffee",
    monogram: "E",
  },

  seo: {
    title: "Ember & Oak Coffee | Espresso Bar in Phoenixville, PA",
    description: "Ember & Oak Coffee offers espresso bar and pour over in Phoenixville, PA. Get in touch to book.",
    keywords: [
      "espresso bar",
      "pour over",
      "pastries",
      "Phoenixville, PA",
    ],
    schemaType: "CafeOrCoffeeShop",
  },

  contact: {
    phoneDisplay: "(610) 555-0142",
    phoneHref: "+16105550142",
    address: {
      locality: "Phoenixville",
      region: "PA",
      country: "US",
    },
    hours: [
      { days: "Mon – Fri", time: "7:00 AM – 4:00 PM" },
      { days: "Sat – Sun", time: "8:00 AM – 3:00 PM" },
    ],
  },

  colors: {
    background: "#fdf9f5",
    foreground: "#2f2621",
    card: "#fffdfb",
    primary: "#c46a3c",
    primaryForeground: "#ffffff",
    secondary: "#f0d9c2",
    secondaryForeground: "#2f2621",
    muted: "#f7efe7",
    mutedForeground: "#7d6a5c",
    accent: "#7a3520",
    accentForeground: "#ffffff",
    border: "#ecdccd",
    radius: "0.75rem",
  },

  hero: {
    eyebrow: "Phoenixville, PA",
    headline: "Espresso Bar,\nPour Over & Pastries",
    subheadline: "Great espresso bar and pour over in Phoenixville, PA — come in, leave feeling brilliant.",
    primaryCta: { label: "Book Now", href: "#contact" },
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
        name: "Espresso Bar",
        description: "Professional espresso bar tailored to you, in Phoenixville, PA.",
      },
      {
        icon: "sparkles",
        name: "Pour Over",
        description: "Professional pour over tailored to you, in Phoenixville, PA.",
      },
      {
        icon: "sparkles",
        name: "Pastries",
        description: "Professional pastries tailored to you, in Phoenixville, PA.",
      },
    ],
  },

  about: {
    badge: "About Us",
    heading: "Ember & Oak Coffee",
    paragraphs: [
      "Ember & Oak is a small-batch coffee bar on the main strip in Phoenixville. We roast in small runs, pull shots on a lever machine, and bake the pastries that go with them.",
      "We opened because the neighborhood needed a place to sit down with a properly made coffee and not be rushed out of it. That is still the whole idea.",
    ],
    highlights: [
      "Small-batch roast",
      "Baked in-house",
      "Walk-in friendly",
    ],
  },

  gallery: {
    heading: "Gallery",
    subheading: "A look at our work",
    items: [
      { src: "/images/placeholder-1.png", alt: "Ember & Oak Coffee — work sample 1" },
      { src: "/images/placeholder-2.png", alt: "Ember & Oak Coffee — work sample 2" },
      { src: "/images/placeholder-3.png", alt: "Ember & Oak Coffee — work sample 3" },
      { src: "/images/placeholder-4.png", alt: "Ember & Oak Coffee — work sample 4" },
      { src: "/images/placeholder-5.png", alt: "Ember & Oak Coffee — work sample 5" },
      { src: "/images/placeholder-6.png", alt: "Ember & Oak Coffee — work sample 6" },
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
    intro: "Call, text, or send a message below. We'll get you sorted in no time.",
    ctaHeading: "Ready to book with Ember & Oak Coffee?",
    ctaBody: "Call or message to grab a slot. We'll squeeze you in if we can.",
    ctaLabel: "Call Now",
  },

  footer: {
    blurb: "Ember & Oak Coffee — espresso bar and pour over in Phoenixville, PA.",
    hoursNote: "Hours may vary. Call to confirm.",
  },
};

export default site;
