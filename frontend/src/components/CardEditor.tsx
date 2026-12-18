"use client";
import { useState } from "react";
import Icon from "./Icon";
import { api, json } from "@/lib/api";
import type { Card, CardUpdate, ContactIn, Kind } from "@/lib/types";
import { useToast } from "./Toast";

const KINDS: Kind[] = ["phone", "email", "website", "social"];
const TEXT_FIELDS = [
  ["full_name", "Name"], ["job_title", "Job title"], ["company", "Company"], ["department", "Department"],
] as const;

let seq = 0;
const key = () => ++seq;
type ContactRow = ContactIn & { k: number };
type ExtraRow = { k: number; key: string; value: string };

export default function CardEditor({ card, photo, onSaved, onCancel }: {
  card: Card;
  photo: (actions: React.ReactNode) => React.ReactNode;
  onSaved: (c: Card) => void;
  onCancel: () => void;
}) {
  const toast = useToast();
  const [form, setForm] = useState({
    full_name: card.full_name ?? "", job_title: card.job_title ?? "", company: card.company ?? "",
    department: card.department ?? "", address: card.address ?? "", notes: card.notes ?? "",
  });
  const [contacts, setContacts] = useState<ContactRow[]>(
    card.contacts.map((c) => ({ k: key(), kind: c.kind, label: c.label ?? "", value: c.value })),
  );
  const [extra, setExtra] = useState<ExtraRow[]>(
    Object.entries(card.extra ?? {}).map(([k, v]) => ({ k: key(), key: k, value: v })),
  );
  const [saving, setSaving] = useState(false);

  const setContact = (k: number, patch: Partial<ContactIn>) =>
    setContacts((l) => l.map((c) => (c.k === k ? { ...c, ...patch } : c)));
  const setExtraRow = (k: number, patch: Partial<ExtraRow>) =>
    setExtra((l) => l.map((r) => (r.k === k ? { ...r, ...patch } : r)));

  async function save() {
    setSaving(true);
    try {
      const patch: CardUpdate = {
        ...form,
        contacts: contacts
          .map((c) => ({ kind: c.kind, label: c.label?.trim() || null, value: c.value.trim() }))
          .filter((c) => c.value),
        extra: Object.fromEntries(
          extra.map((r) => [r.key.trim(), r.value.trim()] as const).filter(([k, v]) => k && v),
        ),
      };
      onSaved(await api<Card>(`/cards/${card.id}`, json("PATCH", patch)));
      toast("Changes saved");
    } catch (e) {
      toast(e instanceof Error ? e.message : "Could not save");
      setSaving(false);
    }
  }

  const actions = (
    <>
      <button className="btn primary" type="button" disabled={saving} onClick={save}>Save changes</button>
      <button className="btn" type="button" onClick={onCancel}>Cancel</button>
    </>
  );

  return (
    <div className="detail">
      {photo(actions)}
      <div>
        <h1>Edit details</h1>
        {TEXT_FIELDS.map(([name, label]) => (
          <div className="field" key={name}>
            <label htmlFor={`f-${name}`}>{label}</label>
            <input className="in" id={`f-${name}`} type="text" value={form[name]}
              onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
          </div>
        ))}
        {(["address", "notes"] as const).map((name) => (
          <div className="field" key={name}>
            <label htmlFor={`f-${name}`}>{name === "address" ? "Address" : "Notes"}</label>
            <textarea className="in" id={`f-${name}`} rows={3} value={form[name]}
              onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
          </div>
        ))}

        <section className="card-box panel">
          <h2><Icon name="phone" />Phones, emails, websites</h2>
          {contacts.map((c) => (
            <div className="edit-row" key={c.k}>
              <select className="in" aria-label="Type" value={c.kind} onChange={(e) => setContact(c.k, { kind: e.target.value as Kind })}>
                {KINDS.map((k) => <option key={k} value={k}>{k}</option>)}
              </select>
              <input className="in" type="text" placeholder="Value" aria-label="Value" value={c.value}
                onChange={(e) => setContact(c.k, { value: e.target.value })} />
              <input className="in" type="text" placeholder="Label" aria-label="Label" value={c.label ?? ""}
                onChange={(e) => setContact(c.k, { label: e.target.value })} />
              <button className="btn sm danger" type="button" onClick={() => setContacts((l) => l.filter((x) => x.k !== c.k))}>Remove</button>
            </div>
          ))}
          <button className="btn sm add" type="button"
            onClick={() => setContacts((l) => [...l, { k: key(), kind: "phone", label: "", value: "" }])}>Add contact</button>
        </section>

        <section className="card-box panel">
          <h2><Icon name="list" />More details</h2>
          {extra.map((r) => (
            <div className="edit-row" key={r.k}>
              <input className="in" type="text" placeholder="Label" aria-label="Detail label" value={r.key}
                onChange={(e) => setExtraRow(r.k, { key: e.target.value })} />
              <input className="in" type="text" placeholder="Value" aria-label="Detail value" value={r.value}
                onChange={(e) => setExtraRow(r.k, { value: e.target.value })} />
              <span />
              <button className="btn sm danger" type="button" onClick={() => setExtra((l) => l.filter((x) => x.k !== r.k))}>Remove</button>
            </div>
          ))}
          <button className="btn sm add" type="button"
            onClick={() => setExtra((l) => [...l, { k: key(), key: "", value: "" }])}>Add detail</button>
        </section>
      </div>
    </div>
  );
}
