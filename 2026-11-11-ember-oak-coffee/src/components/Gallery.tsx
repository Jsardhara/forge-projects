"use client";

import { useState } from "react";
import Image from "next/image";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import SectionHeading from "@/components/SectionHeading";
import { ZoomIn } from "lucide-react";
import site from "@/site.config";

export default function Gallery() {
  const [selectedImage, setSelectedImage] = useState<number | null>(null);
  const { gallery } = site;

  return (
    <section id="gallery" className="py-16 md:py-24">
      <div className="mx-auto max-w-6xl px-4">
        <SectionHeading title={gallery.heading} subtitle={gallery.subheading} />

        <div className="mt-12 grid grid-cols-2 gap-4 md:grid-cols-3">
          {gallery.items.map((item, i) => (
            <Dialog key={item.src} open={selectedImage === i} onOpenChange={(o: boolean) => setSelectedImage(o ? i : null)}>
              <DialogTrigger>
                <div className="group relative aspect-square w-full cursor-pointer overflow-hidden rounded-xl bg-muted">
                  <Image
                    src={item.src}
                    alt={item.alt}
                    fill
                    sizes="(max-width: 768px) 50vw, 33vw"
                    className="object-cover transition-transform duration-300 group-hover:scale-105"
                  />
                  <div className="absolute inset-0 flex items-center justify-center bg-black/0 transition-colors duration-300 group-hover:bg-black/30">
                    <ZoomIn className="h-8 w-8 text-white opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
                  </div>
                </div>
              </DialogTrigger>
              <DialogContent className="max-w-2xl p-0">
                <Image
                  src={item.src}
                  alt={item.alt}
                  width={800}
                  height={800}
                  className="w-full rounded-lg"
                />
              </DialogContent>
            </Dialog>
          ))}
        </div>

        {gallery.note && (
          <p className="mt-6 text-center text-xs text-muted-foreground">
            {gallery.note}
          </p>
        )}
      </div>
    </section>
  );
}
