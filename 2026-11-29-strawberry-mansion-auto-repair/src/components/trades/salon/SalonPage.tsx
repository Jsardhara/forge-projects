import site from "@/site.config";
import Navbar from "@/components/Navbar";
import Hero from "@/components/Hero";
import Services from "@/components/Services";
import About from "@/components/About";
import Gallery from "@/components/Gallery";
import Reviews from "@/components/Reviews";
import Contact from "@/components/Contact";
import Footer from "@/components/Footer";

/**
 * The original salon layout, unchanged: this is the variant proved on the
 * Brows & Beauty build (12/12 on verify_site.py). Kept in its own module so a
 * change to a trade page cannot alter it.
 */
export default function SalonPage() {
  const s = site.sections;
  return (
    <main className="min-h-screen">
      <Navbar />
      {s.hero && <Hero />}
      {s.services && <Services />}
      {s.about && <About />}
      {s.gallery && <Gallery />}
      {s.reviews && <Reviews />}
      {s.contact && <Contact />}
      <Footer />
    </main>
  );
}
