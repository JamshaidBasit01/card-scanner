import Link from "next/link";
import Icon, { type IconName } from "./Icon";
import type { Card, Contact, Kind } from "@/lib/types";
import { displayName, initials, tagFor } from "@/lib/format";

const GROUPS: [string, IconName, Kind][] = [
  ["Phones", "phone", "phone"],
  ["Emails", "mail", "email"],
  ["Websites", "globe", "website"],
  ["Social", "at", "social"],
];

const Chip = ({ c }: { c: Contact }) => (
  <span className="chip">
    <span className="t">{tagFor(c)}</span>
    {c.value}
  </span>
);

export default function ScanResult({ card, onAgain }: { card: Card; onAgain: () => void }) {
  const sub = [card.job_title, card.company].filter(Boolean).join(" at ");
  const pct = Math.round(card.confidence * 100);
  const similar = card.similar_card_ids?.length > 0;

  return (
    <>
      {card.is_duplicate && (
        <div className="review" style={{ background: "var(--accent-soft)", color: "var(--accent)" }}>
          <strong><Icon name="alert" />{similar ? "Possible duplicate" : "Already scanned"}</strong>
          <span className="small">
            {similar
              ? "A saved card shares a phone number or email with this one."
              : "This exact image was saved before, so we opened that copy."}
          </span>
        </div>
      )}

      <div className="who">
        <div className="avatar">{initials(card)}</div>
        <div>
          <h2>{displayName(card)}</h2>
          {sub && <div className="muted">{sub}</div>}
        </div>
      </div>

      <div>
        <div className="muted small" style={{ display: "flex", justifyContent: "space-between", marginBottom: ".4rem" }}>
          <span>Completeness</span>
          <b>{pct}%</b>
        </div>
        <div className="meter"><i style={{ width: `${pct}%` }} /></div>
      </div>

      {GROUPS.map(([title, ic, kind]) => {
        const items = card.contacts.filter((c) => c.kind === kind);
        return items.length ? (
          <div key={kind}>
            <div className="muted small" style={{ display: "flex", gap: ".4rem", alignItems: "center", marginBottom: ".4rem" }}>
              <Icon name={ic} />{title}
            </div>
            <div className="chips">{items.map((c) => <Chip key={c.id} c={c} />)}</div>
          </div>
        ) : null;
      })}

      {card.address && (
        <div className="muted small" style={{ display: "flex", gap: ".5rem", alignItems: "flex-start" }}>
          <Icon name="pin" />{card.address}
        </div>
      )}

      {card.review?.length > 0 && (
        <div className="review">
          <strong><Icon name="alert" />Please double-check</strong>
          <ul>{card.review.map((r, i) => <li key={i}>{r}</li>)}</ul>
        </div>
      )}

      <div className="controls" style={{ marginTop: ".2rem" }}>
        <Link className="btn primary grow" href={`/card/?id=${card.id}`} autoFocus>
          <Icon name="check" />Show saved details
        </Link>
        <button className="btn" type="button" onClick={onAgain}>Scan another</button>
      </div>
    </>
  );
}
