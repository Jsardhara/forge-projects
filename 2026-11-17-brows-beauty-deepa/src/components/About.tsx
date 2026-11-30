import Image from "next/image";
import { ImagePlus } from "lucide-react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import site from "@/site.config";

export default function About() {
  const { about, brand } = site;

  return (
    <section id="about" className="bg-muted/50 py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4">
        <div className="grid items-center gap-12 md:grid-cols-2">
          {/* Photo slot: a real photo when the owner has given one, otherwise an
              explicit empty slot — never a stock face and never a stock claim. */}
          <div className="flex justify-center">
            <div className="relative">
              <div className="absolute -inset-4 rounded-full bg-gradient-to-br from-primary/20 to-secondary/20 blur-xl" />
              {about.photo ? (
                <div className="relative h-64 w-64 overflow-hidden rounded-full border-4 border-background shadow-xl md:h-80 md:w-80">
                  <Image
                    src={about.photo.src}
                    alt={about.photo.alt}
                    fill
                    sizes="(max-width: 768px) 16rem, 20rem"
                    className="object-cover"
                  />
                </div>
              ) : (
                <div
                  data-testid="photo-slot"
                  className="relative flex h-64 w-64 flex-col items-center justify-center gap-3 rounded-full border-4 border-dashed border-primary/30 bg-background text-center shadow-inner md:h-80 md:w-80"
                >
                  <ImagePlus className="h-10 w-10 text-primary/50" />
                  <p className="px-8 font-heading text-sm font-semibold text-foreground">
                    Your photo here
                  </p>
                  <p className="px-8 text-xs text-muted-foreground">
                    Send one and it goes in this circle.
                  </p>
                  <Avatar className="sr-only">
                    <AvatarFallback>{brand.monogram}</AvatarFallback>
                  </Avatar>
                </div>
              )}
            </div>
          </div>

          {/* Bio */}
          <div>
            <Badge variant="secondary" className="mb-4">
              {about.badge}
            </Badge>
            <h2 className="font-heading text-3xl font-bold text-foreground md:text-4xl">
              {about.heading}
            </h2>
            <div className="mt-3 h-1 w-16 rounded-full bg-secondary" />
            <div className="mt-6 space-y-4 leading-relaxed text-muted-foreground">
              {about.paragraphs.map((p, i) => (
                <p key={`about-${i}`}>{p}</p>
              ))}
            </div>
            {about.highlights.length > 0 && (
              <div className="mt-6 flex flex-wrap gap-3">
                {about.highlights.map((h) => (
                  <Badge key={h} variant="outline">
                    {h}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
