import {
  Car,
  Clock,
  Coffee,
  Eye,
  Flower2,
  Heart,
  Leaf,
  MapPin,
  Palette,
  Phone,
  Scissors,
  Shield,
  Smile,
  Sparkles,
  Star,
  Users,
  Wrench,
  Zap,
  type LucideIcon,
} from "lucide-react";
import type { IconName } from "./site-types";

/**
 * Fixed allowlist of icons a config may reference.
 * Keeping this closed means a typo in site.config.ts fails at build time
 * instead of silently rendering a blank tile.
 */
const ICONS: Record<IconName, LucideIcon> = {
  scissors: Scissors,
  sparkles: Sparkles,
  eye: Eye,
  flower: Flower2,
  palette: Palette,
  smile: Smile,
  star: Star,
  heart: Heart,
  users: Users,
  mapPin: MapPin,
  clock: Clock,
  phone: Phone,
  wrench: Wrench,
  car: Car,
  coffee: Coffee,
  leaf: Leaf,
  shield: Shield,
  zap: Zap,
};

export function iconFor(name: IconName): LucideIcon {
  const icon = ICONS[name];
  if (!icon) {
    throw new Error(
      `Unknown icon "${name}". Valid icons: ${Object.keys(ICONS).join(", ")}`,
    );
  }
  return icon;
}
