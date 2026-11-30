import fs from "node:fs";
import path from "node:path";
import type { SiteConfig } from "./site-types";

/**
 * Validates site.config.ts when the site is built.
 *
 * Called from `app/layout.tsx`, so `next build` aborts with a readable message
 * if the config is incomplete or points at an image that does not exist.
 * A broken site must never reach a deploy.
 */
export function validateSite(site: SiteConfig): void {
  const errors: string[] = [];
  const warnings: string[] = [];

  const required: [string, string | undefined][] = [
    ["date", site.date],
    ["slug", site.slug],
    ["brand.name", site.brand?.name],
    ["seo.title", site.seo?.title],
    ["seo.description", site.seo?.description],
    ["seo.schemaType", site.seo?.schemaType],
    ["contact.address.locality", site.contact?.address?.locality],
    ["hero.headline", site.hero?.headline],
    ["hero.subheadline", site.hero?.subheadline],
    ["services.heading", site.services?.heading],
    ["about.heading", site.about?.heading],
  ];

  for (const [label, value] of required) {
    if (!value || !String(value).trim()) errors.push(`${label} is empty`);
  }

  // A phone is optional — an owner who has not supplied one gets no phone row and
  // no call button, never a placeholder number. If one IS supplied it must be
  // dialable, and the site must carry at least one way to book.
  if (site.contact?.phoneDisplay && !site.contact?.phoneHref) {
    errors.push("contact.phoneDisplay is set but contact.phoneHref is missing");
  }
  if (!site.contact?.phoneHref && !site.contact?.bookingUrl) {
    warnings.push(
      "no phone and no booking URL — the site's booking action falls back to #contact",
    );
  }

  if (site.slug && !/^[a-z0-9][a-z0-9-]*$/.test(site.slug)) {
    errors.push(`slug must be lowercase kebab-case, got "${site.slug}"`);
  }
  if (site.contact?.phoneHref && !/^\+?[0-9]{7,15}$/.test(site.contact.phoneHref)) {
    errors.push(
      `contact.phoneHref must be digits (with optional +), got "${site.contact.phoneHref}"`,
    );
  }
  if (site.seo?.title && site.seo.title.length > 70) {
    warnings.push(`seo.title is ${site.seo.title.length} chars (aim <= 60)`);
  }
  if (site.seo?.description && site.seo.description.length > 165) {
    warnings.push(
      `seo.description is ${site.seo.description.length} chars (aim 140-160)`,
    );
  }

  for (const [key, value] of Object.entries(site.colors ?? {})) {
    if (typeof value !== "string" || !value.trim()) {
      errors.push(`colors.${key} is empty`);
    } else if (key !== "radius" && !/^(#[0-9a-f]{3,8}|oklch\(.+\))$/i.test(value)) {
      errors.push(`colors.${key} should be a hex or oklch colour, got "${value}"`);
    }
  }

  if (site.sections?.services && !site.services?.items?.length) {
    errors.push("section 'services' is enabled but services.items is empty");
  }
  if (site.sections?.about && !site.about?.paragraphs?.length) {
    errors.push("section 'about' is enabled but about.paragraphs is empty");
  }
  if (site.sections?.gallery && !site.gallery?.items?.length) {
    errors.push("section 'gallery' is enabled but gallery.items is empty");
  }

  // ---- trade variant
  const TRADES = ["salon", "auto_repair", "landscaping", "barber", "cleaning", "plumbing"];
  if (site.trade && !TRADES.includes(site.trade)) {
    errors.push(`trade must be one of ${TRADES.join(", ")}, got "${site.trade}"`);
  }
  const tradeData = site.tradeData ?? {};
  if (site.trade && site.trade !== "salon" && !site.tradeData) {
    warnings.push(
      `trade "${site.trade}" has no tradeData — its page will render labelled slots for prices and proof`,
    );
  }
  const badCopy = /(lorem ipsum|\btodo\b|xxx-xxx)/i;
  const flat = JSON.stringify(tradeData);
  if (badCopy.test(flat)) {
    errors.push("tradeData contains placeholder copy (lorem ipsum / TODO / XXX)");
  }
  for (const row of tradeData.priceRanges ?? []) {
    if (!row.service?.trim()) errors.push("tradeData.priceRanges has a row without a service name");
  }
  for (const pkg of tradeData.packages ?? []) {
    if (!pkg.name?.trim()) errors.push("tradeData.packages has a package without a name");
  }
  if (tradeData.mapEmbedUrl && !/^https:\/\//.test(tradeData.mapEmbedUrl)) {
    errors.push(`tradeData.mapEmbedUrl must be https, got "${tradeData.mapEmbedUrl}"`);
  }
  for (const pair of tradeData.beforeAfter ?? []) {
    for (const side of [pair.before, pair.after]) {
      const src = side?.src ?? "";
      if (!src) {
        errors.push("tradeData.beforeAfter has a pair without both images");
        continue;
      }
      if (!fs.existsSync(path.join(process.cwd(), "public", src.replace(/^\//, "")))) {
        errors.push(`before/after image missing on disk: public${src}`);
      }
    }
  }

  // Every image the config points at must exist on disk before we deploy.
  const photo = site.about?.photo;
  if (photo) {
    if (!photo.src) {
      errors.push("about.photo has no src");
    } else if (!fs.existsSync(path.join(process.cwd(), "public", photo.src.replace(/^\//, "")))) {
      errors.push(`about photo missing on disk: public${photo.src}`);
    }
    if (!photo.alt) warnings.push("about.photo has no alt text");
  }

  for (const item of site.gallery?.items ?? []) {
    if (!item.src) {
      errors.push("gallery item has no src");
      continue;
    }
    const diskPath = path.join(process.cwd(), "public", item.src.replace(/^\//, ""));
    if (!fs.existsSync(diskPath)) {
      errors.push(`gallery image missing on disk: public${item.src}`);
    }
    if (!item.alt) warnings.push(`gallery image has no alt text: ${item.src}`);
  }

  for (const w of warnings) console.warn(`[site.config] warn: ${w}`);
  if (errors.length) {
    throw new Error(
      `Invalid src/site.config.ts:\n  - ${errors.join("\n  - ")}`,
    );
  }
}
