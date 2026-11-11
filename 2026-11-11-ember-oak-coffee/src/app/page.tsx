import site from "@/site.config";
import Navbar from "@/components/Navbar";
import Hero from "@/components/Hero";
import Services from "@/components/Services";
import About from "@/components/About";
import Gallery from "@/components/Gallery";
import Reviews from "@/components/Reviews";
import Contact from "@/components/Contact";
import Footer from "@/components/Footer";

export default function Home() {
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
