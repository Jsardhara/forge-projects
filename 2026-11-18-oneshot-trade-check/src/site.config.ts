/**
 * ============================================================================
 *  THE ONLY FILE YOU NEED TO EDIT.
 * ============================================================================
 *  Generated for: Cooper & Blade Barbers
 *  Generated on:  2026-11-18 by scripts/oneshot_site.sh
 * ============================================================================
 */
import type { SiteConfig } from "./lib/site-types";

export const site: SiteConfig = {
  date: "2026-11-18",
  slug: "demo-barber",
  trade: "barber",
  demo: true,

  brand: {
    name: "Cooper & Blade Barbers",
    monogram: "C",
  },

  seo: {
    title: "Cooper & Blade Barbers | Skin Fade in Riverton, PA",
    description: "Cooper & Blade Barbers offers skin fade and classic cut in Riverton, PA. Get in touch to book.",
    keywords: [
      "skin fade",
      "classic cut",
      "beard trim & line-up",
      "hot towel shave",
      "kids cut",
      "cut & beard",
      "Riverton, PA",
    ],
    schemaType: "HairSalon",
  },

  contact: {
    phoneDisplay: "(000) 000-0000",
    phoneHref: "+10000000000",
    address: {
      street: "18 Demo Street",
      locality: "Riverton",
      region: "PA",
      country: "US",
    },
    hours: [
      { days: "Tue – Fri", time: "9:00 AM – 7:00 PM" },
      { days: "Sat", time: "8:00 AM – 4:00 PM" },
      { days: "Sun – Mon: Closed", time: "" },
    ],
  },

  colors: {
    background: "#15120f",
    foreground: "#f6efe3",
    card: "#1e1915",
    primary: "#c9962f",
    primaryForeground: "#15120f",
    secondary: "#2a2320",
    secondaryForeground: "#f6efe3",
    muted: "#211b17",
    mutedForeground: "#a89c8c",
    accent: "#b0413e",
    accentForeground: "#ffffff",
    border: "#322a24",
    radius: "0.125rem",
  },

  hero: {
    eyebrow: "Riverton, PA",
    headline: "Skin Fade,\nClassic Cut & more",
    subheadline: "Trusted skin fade and classic cut in Riverton, PA, delivered with precision and care.",
    primaryCta: { label: "Book a Chair", href: "#contact" },
    secondaryCta: { label: "View Services", href: "#services" },
  },

  sections: {
    hero: true,
    services: true,
    about: true,
    gallery: true,
    reviews: true,
    contact: true,
  },

  tradeData: {
    "priceRanges": [
      {
        "service": "Skin fade",
        "price": "$35"
      },
      {
        "service": "Classic cut",
        "price": "$30"
      },
      {
        "service": "Beard trim & line-up",
        "price": "$18"
      },
      {
        "service": "Hot towel shave",
        "price": "$32"
      },
      {
        "service": "Kids cut (under 12)",
        "price": "$22"
      },
      {
        "service": "Cut & beard",
        "price": "$48"
      }
    ],
    "walkInNote": "Walk-ins welcome Tue–Thu before 2 PM, while a chair is free (DEMO).",
    "bookingNote": "Book online through the shop's app once the link is confirmed — until then call the shop (DEMO)."
  },

  services: {
    heading: "Cuts & Prices",
    subheading: "Every chair, every cut, one price list",
    items: [
      {
        icon: "scissors",
        name: "Skin Fade",
        description: "DEMO description — clipper and razor fade, styled and finished.",
        price: "$35",
      },
      {
        icon: "scissors",
        name: "Classic Cut",
        description: "DEMO description — scissor cut with a wash and blow-dry.",
        price: "$30",
      },
      {
        icon: "smile",
        name: "Beard Trim & Line-Up",
        description: "DEMO description — shape, trim and a clean line on the cheeks and neck.",
        price: "$18",
      },
      {
        icon: "sparkles",
        name: "Hot Towel Shave",
        description: "DEMO description — towel, lather and a straight razor finish.",
        price: "$32",
      },
      {
        icon: "users",
        name: "Kids Cut",
        description: "DEMO description — under-12 cut, no rush, no clipper surprises.",
        price: "$22",
      },
      {
        icon: "star",
        name: "Cut & Beard",
        description: "DEMO description — the full reset: cut plus beard shape.",
        price: "$48",
      },
    ],
  },

  about: {
    badge: "The Shop",
    heading: "Cooper & Blade Barbers",
    paragraphs: [
      "DEMO copy — replace with the shop's real story: the barbers, the chairs, how long the shop has been on the street.",
    ],
    highlights: [
      "DEMO highlight — replace",
    ],
  },

  gallery: {
    heading: "Fresh Cuts",
    subheading: "Straight from the chair",
    items: [
      { src: "/images/placeholder-1.png", alt: "DEMO cut — skin fade, place real photo here" },
      { src: "/images/placeholder-2.png", alt: "DEMO cut — classic scissor cut, place real photo here" },
      { src: "/images/placeholder-3.png", alt: "DEMO cut — beard line-up, place real photo here" },
      { src: "/images/placeholder-4.png", alt: "DEMO cut — kids cut, place real photo here" },
    ],
    note: "Images are placeholders until real photos are supplied.",
  },

  reviews: {
    heading: "From the Regulars",
    subheading: "",
    stats: [
    ],
  },

  contactSection: {
    heading: "Book Your Chair",
    subheading: "Book online, or walk in while the chair is free",
    intro: "Call us, or send a message with your preferred date and we'll confirm availability.",
    ctaHeading: "Saturday slots go first.",
    ctaBody: "Call or send a message to schedule your appointment.",
    ctaLabel: "Call the Shop",
  },

  footer: {
    blurb: "Cooper & Blade Barbers — skin fade and classic cut in Riverton, PA.",
    hoursNote: "Hours may vary. Call to confirm.",
  },
};

export default site;
