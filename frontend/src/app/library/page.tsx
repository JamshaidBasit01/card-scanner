"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import Icon, { type IconName } from "@/components/Icon";
import { api, url } from "@/lib/api";
import { displayName, firstOf, fmtDate, readerName } from "@/lib/format";
import type { Card, CardList, Stats } from "@/lib/types";

const PAGE = 24;

function Line({ icon, text }: { icon: IconName; text?: string }) {
  return text ? <div className="line"><Icon name={icon} />{text}</div> : null;
}

function Tile({ c }: { c: Card }) {
  const sub = [c.job_title, c.company].filter(Boolean).join(" · ");
  return (
    <article className="card-box tile">
      <div className="thumb">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={url(c.image_url)} alt={`Card of ${displayName(c)}`} loading="lazy" />
        {c.review?.length > 0 && <span className="pill warn">Check details</span>}
      </div>
      <div className="body">
        <h3>{displayName(c)}</h3>
        {sub && <div className="muted small">{sub}</div>}
        <div style={{ marginTop: ".5rem", display: "grid", gap: ".2rem" }}>
          <Line icon="phone" text={firstOf(c, "phone")} />
          <Line icon="mail" text={firstOf(c, "email")} />
          <Line icon="globe" text={firstOf(c, "website")?.replace(/^https?:\/\//, "")} />
        </div>
        <div className="row">
          <span className="muted small">{fmtDate(c.created_at)} · {readerName(c)}</span>
          <Link className="btn sm primary" href={`/card/?id=${c.id}`}>Show</Link>
        </div>
      </div>
    </article>
  );
}

export default function LibraryPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [items, setItems] = useState<Card[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [input, setInput] = useState("");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<"new" | "name">("new");
  const token = useRef(0); // ignore responses from outdated requests

  useEffect(() => {
    api<Stats>("/stats").then(setStats).catch(() => {});
  }, []);

  // debounce the search box
  useEffect(() => {
    const t = setTimeout(() => setQ(input.trim()), 250);
    return () => clearTimeout(t);
  }, [input]);

  const load = useCallback(async (reset: boolean, offset: number) => {
    const mine = ++token.current;
    if (reset) setLoading(true);
    setError("");
    try {
      const qs = `limit=${PAGE}&offset=${offset}&sort=${sort}${q ? `&q=${encodeURIComponent(q)}` : ""}`;
      const data = await api<CardList>(`/cards?${qs}`);
      if (mine !== token.current) return;
      setItems((prev) => (reset ? data.items : [...prev, ...data.items]));
      setTotal(data.total);
    } catch (e) {
      if (mine === token.current) setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      if (mine === token.current) setLoading(false);
    }
  }, [q, sort]);

  useEffect(() => { load(true, 0); }, [load]);

  const statList: [number | undefined, string][] = [
    [stats?.cards, "Cards"], [stats?.companies, "Companies"], [stats?.phones, "Phone numbers"],
    [stats?.emails, "Emails"], [stats?.needs_review, "Need a check"],
  ];

  return (
    <main className="wrap">
      <div className="page-head">
        <div>
          <h1>Saved cards</h1>
          <p className="muted" style={{ marginTop: ".4rem" }}>Everything you scanned, read straight from the database.</p>
        </div>
        <div className="actions">
          <Link className="btn ink" href="/"><Icon name="scan" />Scan a card</Link>
          <a className="btn" href={url("/api/cards/export.csv")}>Export CSV</a>
        </div>
      </div>

      {stats && (
        <div className="stats">
          {statList.map(([n, label]) => (
            <div key={label} className="card-box stat"><b>{n ?? 0}</b><span>{label}</span></div>
          ))}
        </div>
      )}

      <div className="toolbar">
        <label className="search">
          <Icon name="search" />
          <input className="in" type="search" value={input} onChange={(e) => setInput(e.target.value)}
            placeholder="Search name, company, phone, email, city…" aria-label="Search cards" />
        </label>
        <select className="in" value={sort} onChange={(e) => setSort(e.target.value as "new" | "name")} aria-label="Sort">
          <option value="new">Newest first</option>
          <option value="name">Name A to Z</option>
        </select>
      </div>

      <div className="grid" aria-live="polite">
        {loading && Array.from({ length: 3 }, (_, i) => <div key={i} className="skeleton" />)}
        {!loading && error && (
          <div className="empty"><h2>Could not load cards</h2><p>{error}</p></div>
        )}
        {!loading && !error && items.map((c) => <Tile key={c.id} c={c} />)}
        {!loading && !error && total === 0 && (
          <div className="empty">
            <h2>{q ? "No cards match your search" : "No cards saved yet"}</h2>
            <p>{q ? "Try a different name, company or number." : "Scan your first card and it will appear here."}</p>
            {!q && <Link className="btn primary" href="/">Scan a card</Link>}
          </div>
        )}
      </div>

      <div className="more">
        {!loading && items.length < total && (
          <button className="btn" type="button" onClick={() => load(false, items.length)}>Load more</button>
        )}
      </div>
    </main>
  );
}
