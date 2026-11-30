import site from "@/site.config";

export interface NavLink {
  href: string;
  label: string;
}

/** Nav links follow whichever sections are enabled in site.config.ts. */
export function navLinks(): NavLink[] {
  const s = site.sections;
  const links: (NavLink | false)[] = [
    s.services && { href: "#services", label: "Services" },
    s.about && { href: "#about", label: "About" },
    s.gallery && { href: "#gallery", label: "Gallery" },
    s.reviews && { href: "#reviews", label: "Reviews" },
    s.contact && { href: "#contact", label: "Contact" },
  ];
  return links.filter((l): l is NavLink => Boolean(l));
}

/** True only when the owner has given a number a visitor could actually dial. */
export function hasPhone(): boolean {
  return Boolean(site.contact.phoneHref);
}

/**
 * Where the primary booking action sends people, best experience first: a real
 * booking page, then a phone call, then the booking section of this page. It is
 * never a dead link and never a destination the owner has not given us.
 */
export function bookingHref(): string {
  return (
    site.contact.bookingUrl ??
    (hasPhone() ? `tel:${site.contact.phoneHref}` : "#contact")
  );
}

/** A label that matches wherever bookingHref() actually goes. */
export function bookingLabel(preferred: string): string {
  if (site.contact.bookingUrl) return preferred;
  if (hasPhone()) return "Call Now";
  return preferred;
}
