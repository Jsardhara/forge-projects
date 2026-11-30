/**
 * Shape of the single source of truth for a generated site.
 * `src/site.config.ts` is the only file an operator should need to edit.
 */

export type IconName =
  | "scissors"
  | "sparkles"
  | "eye"
  | "flower"
  | "palette"
  | "smile"
  | "star"
  | "heart"
  | "users"
  | "mapPin"
  | "clock"
  | "phone"
  | "wrench"
  | "car"
  | "coffee"
  | "leaf"
  | "shield"
  | "zap"
  | "droplet"
  | "truck"
  | "calendarDays"
  | "badgeCheck"
  | "package";

/**
 * Presentation variant. The brief picks one with "trade"; page.tsx dispatches
 * to the layout built for it. Defaults to "salon" so configs generated before
 * trades existed keep rendering exactly as they did.
 */
export type TradeKey =
  | "salon"
  | "auto_repair"
  | "landscaping"
  | "barber"
  | "cleaning"
  | "plumbing";

export type SectionKey =
  | "hero"
  | "services"
  | "about"
  | "gallery"
  | "reviews"
  | "contact";

export interface ColorConfig {
  background: string;
  foreground: string;
  card: string;
  primary: string;
  primaryForeground: string;
  secondary: string;
  secondaryForeground: string;
  muted: string;
  mutedForeground: string;
  accent: string;
  accentForeground: string;
  border: string;
  radius: string;
}

export interface ServiceItem {
  icon: IconName;
  name: string;
  description: string;
  /** Optional price text, e.g. "$15–25". Omit to hide the price line. */
  price?: string;
}

export interface GalleryItem {
  /** Path under /public, e.g. "/images/work-1.jpg". */
  src: string;
  alt: string;
}

export interface StatItem {
  icon: IconName;
  value: string;
  label: string;
}

/* ------------------------------------------------ trade-specific data
 * Optional block emitted by brief_to_config.py from brief.trade_data. Every
 * field is optional: a trade page renders a labelled slot for whatever is
 * missing, so the page never invents a price, a licence or a service area.
 */
export interface TradePrice {
  service: string;
  price?: string;
  note?: string;
}

export interface TradePackage {
  name: string;
  price?: string;
  includes: string[];
  featured?: boolean;
}

export interface TradeSeason {
  season: string;
  items: string[];
}

export interface BeforeAfterItem {
  before: GalleryItem;
  after: GalleryItem;
  caption?: string;
}

export interface TradeBadge {
  label: string;
  detail?: string;
}

export interface TradeData {
  priceRanges?: TradePrice[];
  packages?: TradePackage[];
  checklist?: string[];
  trustBadges?: TradeBadge[];
  serviceAreas?: string[];
  seasonal?: TradeSeason[];
  beforeAfter?: BeforeAfterItem[];
  walkInNote?: string;
  bookingNote?: string;
  license?: string;
  insurance?: string;
  mapEmbedUrl?: string;
  reviewsUrl?: string;
  tow?: { available: boolean; number?: string; href?: string; note?: string };
  emergency?: { available: boolean; note?: string; hours?: string };
}

export interface SiteConfig {
  /** ISO date used to name the project folder, e.g. "2026-11-11". */
  date: string;
  /** Folder / Vercel project slug, e.g. "brows-beauty-deepa". */
  slug: string;
  /** Presentation variant selected by the brief. Absent in pre-trade configs. */
  trade?: TradeKey;
  /** True for a demo build: renders a fixed DEMO banner over the page. */
  demo?: boolean;
  /** Everything the selected trade's layout needs beyond the shared config. */
  tradeData?: TradeData;

  brand: {
    /** Full business name as shown in nav + footer. */
    name: string;
    /** Optional short secondary mark shown after the name, e.g. "by Deepa". */
    suffix?: string;
    /** 1-2 character monogram for the about-section avatar. */
    monogram: string;
  };

  seo: {
    /** Browser tab title. Aim for 50-60 chars. */
    title: string;
    /** Meta description. Aim for 140-160 chars. */
    description: string;
    keywords: string[];
    /** Canonical URL; falls back to the Vercel preview URL when omitted. */
    canonical?: string;
    /** schema.org type for local-business structured data. */
    schemaType: string;
  };

  contact: {
    /**
     * Both are absent when the owner has not supplied a number yet. The site
     * then renders no phone row and no call button rather than inventing one.
     */
    phoneDisplay?: string;
    /** tel: link target, digits only with country code, e.g. "+161****1234". */
    phoneHref?: string;
    email?: string;
    /** schema.org price range, e.g. "$$". Omitted unless the owner states one. */
    priceRange?: string;
    address: {
      street?: string;
      locality: string;
      region: string;
      country: string;
    };
    hours: { days: string; time: string }[];
    /** Optional booking / external CTA link. */
    bookingUrl?: string;
    social?: { label: string; url: string }[];
    /** Formspree form id, e.g. "xpwdqjkl". Omit to hide the contact form. */
    formspreeId?: string;
  };

  colors: ColorConfig;

  hero: {
    eyebrow: string;
    /** Use "\n" for a deliberate line break. */
    headline: string;
    subheadline: string;
    primaryCta: { label: string; href: string };
    secondaryCta: { label: string; href: string };
  };

  /** Toggle whole sections off without deleting code. */
  sections: Record<SectionKey, boolean>;

  services: {
    heading: string;
    subheading: string;
    items: ServiceItem[];
  };

  about: {
    badge: string;
    heading: string;
    /**
     * A real photo of the owner or the space. When absent the About section
     * renders an explicit, empty photo slot instead of a stock face.
     */
    photo?: GalleryItem;
    paragraphs: string[];
    highlights: string[];
  };

  gallery: {
    heading: string;
    subheading: string;
    items: GalleryItem[];
    /** Shown under the grid when images are still placeholders. */
    note?: string;
  };

  reviews: {
    heading: string;
    subheading: string;
    stats: StatItem[];
    cta?: { label: string; href: string };
  };

  contactSection: {
    heading: string;
    subheading: string;
    intro: string;
    ctaHeading: string;
    ctaBody: string;
    ctaLabel: string;
  };

  footer: {
    blurb: string;
    hoursNote: string;
  };
}
