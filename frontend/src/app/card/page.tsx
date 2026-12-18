"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import CardEditor from "@/components/CardEditor";
import Icon, { type IconName } from "@/components/Icon";
import { useToast } from "@/components/Toast";
import { api, url } from "@/lib/api";
import { displayName, fmtDate, hrefFor, initials, readerName, tagFor } from "@/lib/format";
import type { Card, Kind } from "@/lib/types";

const GROUPS: [string, IconName, Kind][] = [
  ["Phone", "phone", "phone"], ["Email", "mail", "email"], ["Website", "globe", "website"], ["Social", "at", "social"],
];

const Back = () => (
  <div className="crumbs"><Link href="/library/"><Icon name="back" />All cards</Link></div>
);

function Failed({ msg }: { msg: string }) {
  return (
    <main className="wrap">
      <div className="empty">
        <h2>Card not available</h2><p>{msg}</p>
        <Link className="btn primary" href="/library/">Back to cards</Link>
      </div>
    </main>
  );
}

function CardView() {
  const id = useSearchParams().get("id");
  const router = useRouter();
  const toast = useToast();
  const [card, setCard] = useState<Card | null>(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);

  useEffect(() => {
    if (!id || !/^\d+$/.test(id)) return setError("No card selected.");
    api<Card>(`/cards/${id}`) // read from the database
      .then((c) => { setCard(c); document.title = `${displayName(c)} · CardVault`; })
      .catch((e: Error) => setError(e.message));
  }, [id]);

  if (error) return <Failed msg={error} />;
  if (!card) return <main className="wrap"><div className="detail"><div className="skeleton" /><div className="skeleton" /></div></main>;

  const copy = (text: string) =>
    navigator.clipboard?.writeText(text).then(() => toast("Copied"), () => toast("Could not copy"));

  async function remove() {
    if (!card || !confirm("Delete this card permanently?")) return;
    try {
      await api(`/cards/${card.id}`, { method: "DELETE" });
      router.push("/library/");
    } catch (e) {
      toast(e instanceof Error ? e.message : "Could not delete");
    }
  }

  const photo = (actions: React.ReactNode) => (
    <aside className="photo">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={url(card.image_url)} alt={`Scanned card of ${displayName(card)}`} />
      <div className="actions">{actions}</div>
    </aside>
  );

  if (editing) {
    return (
      <main className="wrap">
        <Back />
        <CardEditor card={card} photo={photo} onCancel={() => setEditing(false)}
          onSaved={(c) => { setCard(c); setEditing(false); }} />
      </main>
    );
  }

  const extra = Object.entries(card.extra || {});
  const pct = Math.round(card.confidence * 100);
  const sub = [card.job_title, card.department].filter(Boolean).join(" · ");
  const role = [sub, card.full_name ? card.company : null].filter(Boolean).join(" · ");

  return (
    <main className="wrap">
      <Back />
      <div className="detail">
        {photo(
          <>
            <a className="btn primary" href={url(`/api/cards/${card.id}/vcard`)}>Add to contacts</a>
            <button className="btn" type="button" onClick={() => setEditing(true)}>Edit</button>
            <button className="btn danger" type="button" onClick={remove}>Delete</button>
          </>,
        )}
        <div>
          <div className="id-head">
            <div className="avatar">{initials(card)}</div>
            <div>
              <h1>{displayName(card)}</h1>
              {role && <div className="role">{role}</div>}
            </div>
          </div>

          <div className="badges">
            <span className={`pill ${pct >= 80 ? "ok" : ""}`}>{pct}% complete</span>
            <span className="pill acc">Read by {readerName(card)}</span>
            <span className="pill">Saved {fmtDate(card.created_at)}</span>
          </div>

          {card.review?.length > 0 && (
            <div className="review" style={{ marginTop: "1rem" }}>
              <strong><Icon name="alert" />Please double-check</strong>
              <ul>{card.review.map((r, i) => <li key={i}>{r}</li>)}</ul>
              <div><button className="btn sm" type="button" onClick={() => setEditing(true)}>Fix details</button></div>
            </div>
          )}

          {GROUPS.map(([title, ic, kind]) => {
            const items = card.contacts.filter((c) => c.kind === kind);
            if (!items.length) return null;
            return (
              <section className="card-box panel" key={kind}>
                <h2><Icon name={ic} />{title}</h2>
                <ul>
                  {items.map((c) => {
                    const href = hrefFor(c);
                    return (
                      <li className="item" key={c.id}>
                        <span className="tag">{tagFor(c)}</span>
                        <span className="val">
                          {href ? (
                            <a href={href} {...(kind === "website" ? { target: "_blank", rel: "noopener noreferrer" } : {})}>{c.value}</a>
                          ) : c.value}
                        </span>
                        <button className="copy" type="button" onClick={() => copy(c.value)}>Copy</button>
                      </li>
                    );
                  })}
                </ul>
              </section>
            );
          })}

          {card.address && (
            <section className="card-box panel">
              <h2><Icon name="pin" />Address</h2>
              <div className="plain">{card.address}</div>
            </section>
          )}

          {extra.length > 0 && (
            <section className="card-box panel">
              <h2><Icon name="list" />More details</h2>
              <ul>
                {extra.map(([k, v]) => (
                  <li className="item" key={k}><span className="tag">{k}</span><span className="val">{v}</span><span /></li>
                ))}
              </ul>
            </section>
          )}

          {card.notes && (
            <section className="card-box panel">
              <h2><Icon name="note" />Notes</h2>
              <div className="plain">{card.notes}</div>
            </section>
          )}

          {card.raw_text && (
            <details className="card-box panel">
              <summary>Text found on the card</summary>
              <pre>{card.raw_text}</pre>
            </details>
          )}
        </div>
      </div>
    </main>
  );
}

// useSearchParams needs a Suspense boundary for static export.
export default function CardPage() {
  return (
    <Suspense fallback={<main className="wrap"><div className="detail"><div className="skeleton" /><div className="skeleton" /></div></main>}>
      <CardView />
    </Suspense>
  );
}
