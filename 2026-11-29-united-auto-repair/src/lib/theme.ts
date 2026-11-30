import type { CSSProperties } from "react";
import type { ColorConfig } from "./site-types";

/**
 * Turns the palette in src/site.config.ts into CSS custom properties.
 *
 * globals.css maps Tailwind's colour tokens onto these variables
 * (`--color-primary: var(--primary)`), so injecting this object as an inline
 * `:root` style re-themes every component without touching a class name.
 */
export function themeStyle(colors: ColorConfig): CSSProperties {
  return {
    "--background": colors.background,
    "--foreground": colors.foreground,
    "--card": colors.card,
    "--card-foreground": colors.foreground,
    "--popover": colors.card,
    "--popover-foreground": colors.foreground,
    "--primary": colors.primary,
    "--primary-foreground": colors.primaryForeground,
    "--secondary": colors.secondary,
    "--secondary-foreground": colors.secondaryForeground,
    "--muted": colors.muted,
    "--muted-foreground": colors.mutedForeground,
    "--accent": colors.accent,
    "--accent-foreground": colors.accentForeground,
    "--border": colors.border,
    "--input": colors.border,
    "--ring": colors.primary,
    "--radius": colors.radius,
    "--sidebar": colors.muted,
    "--sidebar-foreground": colors.foreground,
    "--sidebar-primary": colors.primary,
    "--sidebar-primary-foreground": colors.primaryForeground,
    "--sidebar-accent": colors.muted,
    "--sidebar-accent-foreground": colors.foreground,
    "--sidebar-border": colors.border,
    "--sidebar-ring": colors.primary,
  } as CSSProperties;
}
