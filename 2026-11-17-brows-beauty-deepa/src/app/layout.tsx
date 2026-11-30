import type { Metadata } from "next";
import { Inter, Playfair_Display } from "next/font/google";
import site from "@/site.config";
import { themeStyle } from "@/lib/theme";
import { validateSite } from "@/lib/validate";
import "./globals.css";

validateSite(site);

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const playfair = Playfair_Display({
  subsets: ["latin"],
  variable: "--font-playfair",
  display: "swap",
});

const { seo, brand, contact } = site;

export const metadata: Metadata = {
  title: seo.title,
  description: seo.description,
  keywords: seo.keywords,
  openGraph: {
    title: seo.title,
    description: seo.description,
    type: "website",
    locale: "en_US",
    siteName: [brand.name, brand.suffix].filter(Boolean).join(" "),
  },
  twitter: {
    card: "summary_large_image",
    title: brand.name,
    description: seo.description,
  },
  ...(seo.canonical ? { alternates: { canonical: seo.canonical } } : {}),
  // A preview or demo must never be indexed: it may describe a business that has not agreed to
  // anything yet. Indexing is switched on only at go-live, by building with SITE_INDEXABLE=1.
  robots:
    process.env.SITE_INDEXABLE === "1"
      ? { index: true, follow: true }
      : { index: false, follow: false },
};

function structuredData() {
  return {
    "@context": "https://schema.org",
    "@type": seo.schemaType,
    name: [brand.name, brand.suffix].filter(Boolean).join(" "),
    description: seo.description,
    address: {
      "@type": "PostalAddress",
      ...(contact.address.street
        ? { streetAddress: contact.address.street }
        : {}),
      addressLocality: contact.address.locality,
      addressRegion: contact.address.region,
      addressCountry: contact.address.country,
    },
    ...(contact.phoneDisplay ? { telephone: contact.phoneDisplay } : {}),
    openingHoursSpecification: contact.hours.map((h) => ({
      "@type": "OpeningHoursSpecification",
      description: `${h.days}: ${h.time}`,
    })),
    ...(contact.priceRange ? { priceRange: contact.priceRange } : {}),
    ...(seo.canonical ? { url: seo.canonical } : {}),
    ...(contact.social?.length
      ? { sameAs: contact.social.map((s) => s.url) }
      : {}),
  };
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${playfair.variable}`}
      style={themeStyle(site.colors)}
    >
      <head>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData()) }}
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
