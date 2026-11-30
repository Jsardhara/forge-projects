import Link from "next/link";
import site from "@/site.config";
import { navLinks } from "@/lib/nav";

export default function Footer() {
  const { brand, contact, footer } = site;
  const links = navLinks();
  const fullName = [brand.name, brand.suffix].filter(Boolean).join(" ");
  const place = [contact.address.locality, contact.address.region]
    .filter(Boolean)
    .join(", ");

  return (
    <footer className="border-t border-border bg-foreground text-background">
      <div className="mx-auto max-w-6xl px-4 py-12">
        <div className="grid gap-8 sm:grid-cols-2 md:grid-cols-3">
          {/* Brand */}
          <div>
            <h3 className="font-heading text-lg font-bold text-white">
              {fullName}
            </h3>
            <p className="mt-2 text-sm text-white/60">{footer.blurb}</p>
            {contact.social?.length ? (
              <div className="mt-4 flex gap-3">
                {contact.social.map((s) => (
                  <a
                    key={s.url}
                    href={s.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex h-9 items-center justify-center rounded-full bg-white/10 px-3 text-xs text-white/70 transition-colors hover:bg-white/20 hover:text-white"
                  >
                    {s.label}
                  </a>
                ))}
              </div>
            ) : null}
          </div>

          {/* Quick Links */}
          <div>
            <h4 className="font-semibold text-white">Quick Links</h4>
            <ul className="mt-3 space-y-2">
              {links.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="text-sm text-white/60 transition-colors hover:text-white"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Hours */}
          <div>
            <h4 className="font-semibold text-white">Hours</h4>
            <ul className="mt-3 space-y-1 text-sm text-white/60">
              {contact.hours.map((h) => (
                <li key={h.days}>
                  <span className="block">{h.days}</span>
                  <span className="block pl-4">{h.time}</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-white/40">{footer.hoursNote}</p>
          </div>
        </div>

        <div className="mt-10 border-t border-white/10 pt-6 text-center text-xs text-white/40">
          <p>
            © {new Date().getFullYear()} {fullName}. All rights reserved.
          </p>
          <p className="mt-1">
            {place}
            {contact.phoneDisplay ? ` · ${contact.phoneDisplay}` : ""}
          </p>
        </div>
      </div>
    </footer>
  );
}
