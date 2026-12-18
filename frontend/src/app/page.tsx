"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import ScanResult from "@/components/ScanResult";
import { api, upload } from "@/lib/api";
import type { Card, Health } from "@/lib/types";

const MAX_MB = 10;
const STEPS = ["Upload", "Extract details", "Save to database"];

const GENERIC = "We couldn't read this card right now. Please try again in a moment.";
// Keeps technical provider details off the screen (the original message stays in the browser console).
function friendly(msg: string): string {
  if (!msg) return GENERIC;
  if (/no ai key|not configured/i.test(msg)) return "Card scanning is not available right now. Please contact your administrator.";
  if (/api error|gemini|claude|openai|anthropic|google|credit|quota|api key|could not read this card|unavailable/i.test(msg)) {
    console.error(msg);
    return GENERIC;
  }
  return msg;
}

export default function ScanPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [step, setStep] = useState(0); // 0 idle, 1..3 progress
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  const [card, setCard] = useState<Card | null>(null);
  const [drag, setDrag] = useState(false);
  const [noKey, setNoKey] = useState(false);
  const fileIn = useRef<HTMLInputElement>(null);
  const camIn = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api<Health>("/health").then((s) => setNoKey(!s.extractor)).catch(() => {});
  }, []);

  // keep the object URL in sync with the selected file and free it afterwards
  useEffect(() => {
    if (!file) return setPreview(null);
    const u = URL.createObjectURL(file);
    setPreview(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);

  const pick = useCallback((f?: File | null) => {
    if (!f) return;
    if (!f.type.startsWith("image/")) return setError("Please choose an image file (JPG, PNG or WebP).");
    if (f.size > MAX_MB * 1024 * 1024) return setError(`That image is over ${MAX_MB} MB. Choose a smaller one.`);
    setFile(f); setCard(null); setError(""); setStep(0); setDone(false);
  }, []);

  const reset = useCallback(() => {
    setFile(null); setCard(null); setError(""); setStep(0); setDone(false);
    if (fileIn.current) fileIn.current.value = "";
    if (camIn.current) camIn.current.value = "";
  }, []);

  // Ctrl+V an image anywhere on the page
  useEffect(() => {
    const onPaste = (e: ClipboardEvent) => {
      const f = [...(e.clipboardData?.files ?? [])].find((x) => x.type.startsWith("image/"));
      if (f && !busy) pick(f);
    };
    document.addEventListener("paste", onPaste);
    return () => document.removeEventListener("paste", onPaste);
  }, [busy, pick]);

  async function scan() {
    if (!file || busy) return;
    setBusy(true); setError(""); setStep(1); setDone(false);
    try {
      const body = new FormData();
      body.append("file", file);
      const result = await upload<Card>("/cards/scan", body, () => setStep(2));
      setStep(3); setDone(true); setCard(result);
    } catch (e) {
      setStep(0);
      setError(friendly(e instanceof Error ? e.message : ""));
    } finally {
      setBusy(false);
    }
  }

  const stepClass = (n: number) => (n < step || (done && n === step) ? "done" : n === step ? "active" : "");

  return (
    <main className="wrap">
      <section className="hero">
        <h1>Scan a visiting card. Keep the contact.</h1>
        <p className="lede">
          Upload a photo of any business card. Every detail is captured, saved to your database, and ready to open anytime.
        </p>
      </section>

      {noKey && (
        <div className="notice" role="alert">
          <Icon name="alert" />
          <div>Card scanning is not available right now. Please contact your administrator.</div>
        </div>
      )}

      <div className="workspace">
        <section>
          <div
            className={`drop${drag ? " drag" : ""}`}
            tabIndex={0}
            role="button"
            aria-label="Choose or drop a business card image"
            onClick={() => !busy && fileIn.current?.click()}
            onKeyDown={(e) => {
              if ((e.key === "Enter" || e.key === " ") && !busy) { e.preventDefault(); fileIn.current?.click(); }
            }}
            onDragEnter={(e) => { e.preventDefault(); setDrag(true); }}
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); if (!busy) pick(e.dataTransfer.files[0]); }}
          >
            <span className="corner tl" /><span className="corner tr" /><span className="corner bl" /><span className="corner br" />
            {!preview && (
              <div className="ph">
                <span className="badge"><Icon name="upload" /></span>
                <strong>Drop a card image here</strong>
                <span className="muted small">or click to browse. JPG, PNG or WebP, up to {MAX_MB} MB. Any layout, any language.</span>
              </div>
            )}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            {preview && <img src={preview} alt="Selected business card" />}
            {busy && <div className="beam" />}
          </div>

          <input ref={fileIn} type="file" accept="image/*" hidden onChange={(e) => pick(e.target.files?.[0])} />
          <input ref={camIn} type="file" accept="image/*" capture="environment" hidden onChange={(e) => pick(e.target.files?.[0])} />

          <div className="controls">
            <button className="btn" type="button" onClick={() => !busy && camIn.current?.click()}>
              <Icon name="camera" />Take photo
            </button>
            <button className="btn primary grow" type="button" disabled={!file || busy} onClick={scan}>
              Scan and save
            </button>
            {file && (
              <button className="btn ghost" type="button" disabled={busy} onClick={reset}>Clear</button>
            )}
          </div>

          <ol className="steps" aria-label="Progress">
            {STEPS.map((label, i) => (
              <li key={label} className={stepClass(i + 1)}>
                <span className="n">{i + 1}</span>{label}
              </li>
            ))}
          </ol>

          {error && (
            <div role="alert">
              <div className="err"><Icon name="alert" />{error}</div>
            </div>
          )}
        </section>

        <section className="card-box out" aria-live="polite">
          {card ? (
            <ScanResult card={card} onAgain={reset} />
          ) : (
            <div className="out-empty">
              <h2>Extracted details will appear here</h2>
              <p className="muted small">Name, job title, company, every phone and email, websites, address and any extra labelled info.</p>
              <div className="ghost-row" style={{ width: "55%", height: 22 }} />
              <div className="ghost-row" style={{ width: "35%" }} />
              <div className="ghost-row" style={{ width: "80%" }} />
              <div className="ghost-row" style={{ width: "70%" }} />
              <div className="ghost-row" style={{ width: "60%" }} />
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
