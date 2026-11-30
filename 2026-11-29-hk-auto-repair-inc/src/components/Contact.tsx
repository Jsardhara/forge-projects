"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent } from "@/components/ui/card";
import SectionHeading from "@/components/SectionHeading";
import { Clock, MapPin, Phone } from "lucide-react";
import site from "@/site.config";
import { bookingHref, hasPhone } from "@/lib/nav";

function slugify(value: string): string {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export default function Contact() {
  const { contact, contactSection, services } = site;
  const place =
    [contact.address.locality, contact.address.region].filter(Boolean).join(", ");
  const fullAddress = [contact.address.street, place]
    .filter(Boolean)
    .join(", ");

  return (
    <section id="contact" className="py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4">
        <SectionHeading
          title={contactSection.heading}
          subtitle={contactSection.subheading}
        />

        <div className={`mt-12 grid gap-12 ${contact.formspreeId ? "md:grid-cols-2" : "max-w-2xl"}`}>
          {/* Contact Info */}
          <div className="space-y-8">
            <div>
              <h3 className="font-heading text-xl font-semibold text-foreground">
                Get in Touch
              </h3>
              <p className="mt-2 text-muted-foreground">{contactSection.intro}</p>
            </div>

            <div className="space-y-4">
              {hasPhone() && (
                <div className="flex items-start gap-4">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <Phone className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="font-medium text-foreground">Phone</p>
                    <a
                      href={`tel:${contact.phoneHref}`}
                      className="text-muted-foreground underline-offset-2 hover:text-primary hover:underline"
                    >
                      {contact.phoneDisplay}
                    </a>
                  </div>
                </div>
              )}

              {contact.hours.length > 0 && (
                <div className="flex items-start gap-4">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <Clock className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="font-medium text-foreground">Hours</p>
                    {contact.hours.map((h) => (
                      <p key={h.days} className="text-muted-foreground">
                        {h.days}: {h.time}
                      </p>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex items-start gap-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                  <MapPin className="h-5 w-5" />
                </div>
                <div>
                  <p className="font-medium text-foreground">Location</p>
                  <p className="text-muted-foreground">{fullAddress}</p>
                </div>
              </div>

              {contact.social?.map((s) => (
                <div key={s.url} className="flex items-start gap-4">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <MapPin className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="font-medium text-foreground">{s.label}</p>
                    <a
                      href={s.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-primary underline underline-offset-2 hover:text-primary/80"
                    >
                      Visit us
                    </a>
                  </div>
                </div>
              ))}
            </div>

            <div className="rounded-xl bg-gradient-to-br from-primary/10 to-secondary/10 p-6">
              <p className="font-heading text-lg font-semibold text-foreground">
                {contactSection.ctaHeading}
              </p>
              <p className="mt-2 text-sm text-muted-foreground">
                {contactSection.ctaBody}
              </p>
              {hasPhone() || contact.bookingUrl ? (
                <a
                  href={bookingHref()}
                  className="mt-4 inline-flex h-10 items-center justify-center rounded-lg bg-secondary px-4 text-sm font-semibold text-secondary-foreground transition-colors hover:bg-secondary/90"
                >
                  {hasPhone() && !contact.bookingUrl ? (
                    <Phone className="mr-2 h-4 w-4" />
                  ) : null}
                  {contactSection.ctaLabel}
                </a>
              ) : (
                /* The one thing missing here is a number we are not allowed to invent. */
                <div
                  data-testid="call-slot"
                  className="mt-4 rounded-lg border-2 border-dashed border-primary/30 p-3 text-center"
                >
                  <p className="text-sm font-medium text-foreground">
                    Add a phone number and this becomes a one-tap call button
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Contact Form */}
          {contact.formspreeId && (
            <div>
              <Card className="border-border">
                <CardContent className="p-6">
                  <h3 className="font-heading text-lg font-semibold text-foreground">
                    Send a Message
                  </h3>
                  <form
                    action={`https://formspree.io/f/${contact.formspreeId}`}
                    method="POST"
                    className="mt-6 space-y-4"
                  >
                    <div>
                      <label
                        htmlFor="name"
                        className="mb-1 block text-sm font-medium text-foreground"
                      >
                        Name
                      </label>
                      <Input
                        id="name"
                        name="name"
                        placeholder="Your name"
                        required
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="phone"
                        className="mb-1 block text-sm font-medium text-foreground"
                      >
                        Phone
                      </label>
                      <Input
                        id="phone"
                        name="phone"
                        type="tel"
                        placeholder={contact.phoneDisplay}
                        required
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="service"
                        className="mb-1 block text-sm font-medium text-foreground"
                      >
                        Service Interested In
                      </label>
                      <select
                        id="service"
                        name="service"
                        className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                      >
                        <option value="">Select a service</option>
                        {services.items.map((s) => (
                          <option key={s.name} value={slugify(s.name)}>
                            {s.name}
                          </option>
                        ))}
                        <option value="other">Other / Not Sure</option>
                      </select>
                    </div>
                    <div>
                      <label
                        htmlFor="message"
                        className="mb-1 block text-sm font-medium text-foreground"
                      >
                        Message
                      </label>
                      <Textarea
                        id="message"
                        name="message"
                        placeholder="Tell us what you're looking for..."
                        rows={4}
                      />
                    </div>
                    <Button
                      type="submit"
                      className="w-full bg-primary text-primary-foreground hover:bg-primary/90"
                    >
                      Send Message
                    </Button>
                  </form>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
