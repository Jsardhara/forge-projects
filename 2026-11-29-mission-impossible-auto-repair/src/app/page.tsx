import type { ComponentType } from "react";
import site from "@/site.config";
import type { TradeKey } from "@/lib/site-types";
import DemoBanner from "@/components/trades/shared/DemoBanner";
import SalonPage from "@/components/trades/salon/SalonPage";
import AutoRepairPage from "@/components/trades/auto-repair/AutoRepairPage";
import LandscapingPage from "@/components/trades/landscaping/LandscapingPage";
import BarberPage from "@/components/trades/barber/BarberPage";
import CleaningPage from "@/components/trades/cleaning/CleaningPage";
import PlumbingPage from "@/components/trades/plumbing/PlumbingPage";

/**
 * One build, one trade. The brief picks it ("trade": "auto_repair") and
 * brief_to_config.py writes it into site.config.ts. A config generated before
 * trades existed has no `trade`, and renders the salon layout it was built for.
 */
const PAGES: Record<TradeKey, ComponentType> = {
  salon: SalonPage,
  auto_repair: AutoRepairPage,
  landscaping: LandscapingPage,
  barber: BarberPage,
  cleaning: CleaningPage,
  plumbing: PlumbingPage,
};

export default function Home() {
  const trade = (site.trade ?? "salon") as TradeKey;
  const Page = PAGES[trade] ?? SalonPage;
  return (
    <>
      <DemoBanner />
      <Page />
    </>
  );
}
