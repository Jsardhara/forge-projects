"use client";

import { useState } from "react";
import Link from "next/link";
import { Button, buttonVariants } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Menu, Phone } from "lucide-react";
import site from "@/site.config";
import { bookingHref, bookingLabel, hasPhone, navLinks } from "@/lib/nav";

const CTA_CLASS =
  "bg-secondary text-secondary-foreground hover:bg-secondary/90";

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const links = navLinks();
  const book = bookingHref();
  const { brand, contact } = site;

  return (
    <nav className="sticky top-0 z-50 w-full border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2">
          <span className="font-heading text-xl font-bold text-primary">
            {brand.name}
          </span>
          {brand.suffix && (
            <span className="text-sm text-muted-foreground">
              {brand.suffix}
            </span>
          )}
        </Link>

        {/* Desktop Nav */}
        <div className="hidden items-center gap-6 md:flex">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-foreground transition-colors hover:text-primary"
            >
              {link.label}
            </Link>
          ))}
          <a href={book} className={buttonVariants({ size: "sm", className: CTA_CLASS })}>
            {hasPhone() && !site.contact.bookingUrl ? <Phone className="mr-2 h-4 w-4" /> : null}
            {bookingLabel(site.hero.primaryCta.label)}
          </a>
        </div>

        {/* Mobile Nav */}
        <div className="flex items-center gap-2 md:hidden">
          {hasPhone() && (
            <a
              href={`tel:${contact.phoneHref}`}
              aria-label="Call us"
              className={buttonVariants({ variant: "ghost", size: "sm", className: "text-primary" })}
            >
              <Phone className="h-4 w-4" />
            </a>
          )}
          <Sheet open={open} onOpenChange={setOpen}>
            <SheetTrigger>
              <Button variant="ghost" size="icon" aria-label="Open menu">
                <Menu className="h-5 w-5" />
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="w-64">
              <div className="mt-8 flex flex-col gap-4">
                {links.map((link) => (
                  <Link
                    key={link.href}
                    href={link.href}
                    onClick={() => setOpen(false)}
                    className="text-lg font-medium text-foreground transition-colors hover:text-primary"
                  >
                    {link.label}
                  </Link>
                ))}
                <div className="mt-4 border-t border-border pt-4">
                  <a
                    href={book}
                    onClick={() => setOpen(false)}
                    className={buttonVariants({
                      size: "default",
                      className: `w-full ${CTA_CLASS}`,
                    })}
                  >
                    <Phone className="mr-2 h-4 w-4" />
                    Book Now
                  </a>
                </div>
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </nav>
  );
}
