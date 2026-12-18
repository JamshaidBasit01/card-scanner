"use client";
import { useCallback, useEffect, useState } from "react";
import DataGrid from "@/components/DataGrid";
import Icon from "@/components/Icon";
import { api, json } from "@/lib/api";
import type { DbOverview, QueryResult } from "@/lib/types";

const EXAMPLES: Record<string, string> = {
  "Latest cards": "SELECT id, full_name, company, job_title, created_at FROM cards ORDER BY id DESC LIMIT 20",
  "All phones": "SELECT c.full_name, p.label, p.value FROM contact_points p JOIN cards c ON c.id = p.card_id WHERE p.kind = 'phone' ORDER BY c.id DESC",
  "Cards per company": "SELECT company, COUNT(*) AS cards FROM cards GROUP BY company ORDER BY cards DESC",
  "Contacts per card": "SELECT c.id, c.full_name, COUNT(p.id) AS contacts FROM cards c LEFT JOIN contact_points p ON p.card_id = c.id GROUP BY c.id, c.full_name",
};

const Stat = ({ b, s }: { b: string; s: string }) => (
  <div className="card-box stat"><b>{b}</b><span>{s}</span></div>
);

export default function DatabasePage() {
  const [info, setInfo] = useState<DbOverview | null>(null);
  const [loadError, setLoadError] = useState("");
  const [current, setCurrent] = useState("cards");
  const [sql, setSql] = useState(EXAMPLES["Latest cards"]);
  const [result, setResult] = useState<QueryResult | null>(null);
  const [meta, setMeta] = useState("");
  const [qerr, setQerr] = useState("");

  const load = useCallback(async () => {
    try {
      const o = await api<DbOverview>("/db/overview");
      setInfo(o); setLoadError("");
      setCurrent((c) => (o.tables.some((t) => t.name === c) ? c : o.tables[0]?.name ?? c));
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : "Request failed");
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  async function run(query = sql) {
    setQerr(""); setMeta("Running…");
    try {
      const r = await api<QueryResult>("/db/query", json("POST", { sql: query }));
      setResult(r);
      setMeta(`${r.rows.length} row${r.rows.length === 1 ? "" : "s"}${r.truncated ? " (first 200 shown)" : ""} in ${r.ms} ms`);
    } catch (e) {
      setResult(null); setMeta(""); setQerr(e instanceof Error ? e.message : "Query failed");
    }
  }

  const table = info?.tables.find((t) => t.name === current) ?? info?.tables[0];

  return (
    <main className="wrap">
      <div className="page-head">
        <div>
          <h1>Database</h1>
          <p className="muted" style={{ marginTop: ".4rem" }}>Live view of the tables behind your cards. Read only.</p>
        </div>
        <button className="btn" type="button" onClick={load}><Icon name="refresh" />Refresh</button>
      </div>

      {info && (
        <div className="db-sum">
          <Stat b={info.engine} s="Engine" />
          <Stat b={info.database} s="Database" />
          <Stat b={String(info.tables.length)} s="Tables" />
          <Stat b={String(info.tables.reduce((n, t) => n + t.count, 0))} s="Total rows" />
        </div>
      )}

      {info && (
        <div className="tabs" role="tablist">
          {info.tables.map((t) => (
            <button key={t.name} className="tab" type="button" role="tab" aria-selected={t.name === table?.name}
              onClick={() => setCurrent(t.name)}>
              {t.name}<span className="n">{t.count}</span>
            </button>
          ))}
        </div>
      )}

      <div className="card-box gridwrap">
        {loadError ? (
          <div className="empty"><h2>Database viewer unavailable</h2><p>{loadError}</p></div>
        ) : table ? (
          <DataGrid columns={table.columns} rows={table.rows} />
        ) : null}
      </div>

      <section className="card-box console">
        <h2>SQL console</h2>
        <p className="muted small">Run a read-only SELECT query. Press Ctrl + Enter to run.</p>
        <div className="examples">
          {Object.entries(EXAMPLES).map(([name, q]) => (
            <button key={name} className="pill" type="button" style={{ cursor: "pointer" }}
              onClick={() => { setSql(q); run(q); }}>{name}</button>
          ))}
        </div>
        <textarea className="in" spellCheck={false} aria-label="SQL query" value={sql}
          onChange={(e) => setSql(e.target.value)}
          onKeyDown={(e) => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") run(); }} />
        <div className="controls" style={{ margin: 0 }}>
          <button className="btn primary" type="button" onClick={() => run()}><Icon name="play" />Run query</button>
          <span className="qmeta" style={{ alignSelf: "center" }}>{meta}</span>
        </div>
        {result && <div className="card-box gridwrap"><DataGrid columns={result.columns} rows={result.rows} /></div>}
        {qerr && <div className="err" role="alert"><Icon name="alert" />{qerr}</div>}
      </section>
    </main>
  );
}
