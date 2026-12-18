import type { Card, Contact, Kind } from "./types";

const KIND_LABEL: Record<Kind, string> = { email: "Email", phone: "Phone", website: "Website", social: "Social" };

export const tagFor = (c: Contact) => (c.label ? c.label[0].toUpperCase() + c.label.slice(1) : KIND_LABEL[c.kind]);

export function hrefFor(c: Contact): string | null {
  if (c.kind === "email") return `mailto:${c.value}`;
  if (c.kind === "phone") return `tel:${c.normalized?.startsWith("+") ? c.normalized : c.value.replace(/[^\d+]/g, "")}`;
  if (c.kind === "website" && /^https?:\/\//i.test(c.value)) return c.value;
  return null;
}

export const firstOf = (card: Card, kind: Kind) => card.contacts.find((c) => c.kind === kind)?.value;
export const fmtDate = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
export const displayName = (c: Card) => c.full_name || c.company || "Unnamed card";
export const initials = (c: Card) =>
  displayName(c).split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "?";
export const readerName = (c: Card) => (c.extractor || "").split(":")[0] || "unknown";
