"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent } from "@/components/ui/card";
import site from "@/site.config";
import Slot from "../shared/Slot";

/**
 * The quote form a cleaning customer expects: size, frequency, access notes.
 * With no Formspree id in the brief the form renders disabled with a labelled
 * slot — a submit button that silently drops the request is worse than none.
 */
export default function QuoteForm() {
  const { contact } = site;
  const endpoint = contact.formspreeId ? `https://formspree.io/f/${contact.formspreeId}` : "";

  const field = "mb-1 block text-sm font-medium text-foreground";
  const input =
    "flex h-10 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

  return (
    <section id="quote" className="scroll-mt-20 bg-muted/40 py-16 md:py-24">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 lg:grid-cols-[0.9fr_1.1fr]">
        <div>
          <h2 className="text-3xl text-foreground md:text-4xl">
            Request a quote
          </h2>
          <p className="mt-3 max-w-md text-muted-foreground">
            Tell us the size of the space and how often you need it, and we will
            come back with a price.
          </p>
          <p className="mt-4 max-w-md text-sm text-muted-foreground">
            {site.contactSection.intro}
          </p>
        </div>

        <Card className="border-border">
          <CardContent className="p-6">
            <form action={endpoint || undefined} method="POST" className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="q-name" className={field}>Name</label>
                  <Input id="q-name" name="name" placeholder="Your name" required />
                </div>
                <div>
                  <label htmlFor="q-phone" className={field}>Phone</label>
                  <Input id="q-phone" name="phone" type="tel" placeholder="Best number to reach you" required />
                </div>
              </div>
              <div>
                <label htmlFor="q-place" className={field}>Address or suburb</label>
                <Input id="q-place" name="property" placeholder="Where is the space?" required />
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label htmlFor="q-size" className={field}>Size</label>
                  <select id="q-size" name="size" className={input} defaultValue="">
                    <option value="">Select</option>
                    <option>1 bed</option>
                    <option>2 bed</option>
                    <option>3 bed</option>
                    <option>4+ bed</option>
                    <option>Office</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="q-baths" className={field}>Bathrooms</label>
                  <select id="q-baths" name="bathrooms" className={input} defaultValue="">
                    <option value="">Select</option>
                    <option>1</option>
                    <option>2</option>
                    <option>3+</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="q-freq" className={field}>How often</label>
                  <select id="q-freq" name="frequency" className={input} defaultValue="">
                    <option value="">Select</option>
                    <option>One-off</option>
                    <option>Weekly</option>
                    <option>Fortnightly</option>
                    <option>Monthly</option>
                  </select>
                </div>
              </div>
              <div>
                <label htmlFor="q-notes" className={field}>Anything we should know</label>
                <Textarea id="q-notes" name="message" rows={3} placeholder="Pets, access, problem areas…" />
              </div>
              <Button
                type="submit"
                disabled={!endpoint}
                className="w-full bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-60"
              >
                Request my quote
              </Button>
            </form>
            {!endpoint ? (
              <Slot
                label="Quote form endpoint"
                hint="Add a Formspree id and this button starts delivering requests."
                className="mt-4"
              />
            ) : null}
          </CardContent>
        </Card>
      </div>
    </section>
  );
}
