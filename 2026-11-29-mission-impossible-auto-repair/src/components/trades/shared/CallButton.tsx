import { Phone } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import site from "@/site.config";
import Slot from "./Slot";

/**
 * A one-tap call button — or, with no number in the brief, a labelled slot.
 * The fallback is never a made-up number: a wrong number sends a customer to
 * a stranger, an empty slot sends them to the owner's question list.
 */
export default function CallButton({
  label,
  className = "",
  outline = false,
}: {
  label: string;
  className?: string;
  outline?: boolean;
}) {
  const { contact } = site;
  if (!contact.phoneHref) {
    return (
      <Slot
        label="Phone number"
        hint={`Add a number and this becomes a "${label}" button.`}
      />
    );
  }
  const cls = outline
    ? buttonVariants({ size: "lg", variant: "outline", className })
    : buttonVariants({
        size: "lg",
        className: `bg-accent text-accent-foreground hover:bg-accent/90 ${className}`,
      });
  return (
    <a href={`tel:${contact.phoneHref}`} className={cls}>
      <Phone className="mr-2 h-5 w-5" />
      {label}
    </a>
  );
}
