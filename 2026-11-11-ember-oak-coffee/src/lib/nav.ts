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

/** Where the primary CTA sends people: explicit booking URL, else #contact. */
export function bookingHref(): string {
  return site.contact.bookingUrl ?? "#contact";
}
