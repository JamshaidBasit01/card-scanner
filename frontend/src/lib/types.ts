export type Kind = "email" | "phone" | "website" | "social";

export interface ContactIn {
  kind: Kind;
  label: string | null;
  value: string;
}

export interface Contact extends ContactIn {
  id: number;
  normalized: string | null;
}

export interface Card {
  id: number;
  full_name: string | null;
  job_title: string | null;
  company: string | null;
  department: string | null;
  address: string | null;
  notes: string | null;
  extra: Record<string, string>;
  raw_text: string | null;
  image_url: string;
  confidence: number;
  extractor: string;
  review: string[];
  created_at: string;
  updated_at: string;
  contacts: Contact[];
  is_duplicate: boolean;
  similar_card_ids: number[];
}

export interface CardList {
  items: Card[];
  total: number;
}

export interface CardUpdate {
  full_name: string;
  job_title: string;
  company: string;
  department: string;
  address: string;
  notes: string;
  extra: Record<string, string>;
  contacts: ContactIn[];
}

export interface Stats {
  cards: number;
  companies: number;
  emails: number;
  phones: number;
  needs_review: number;
}

export interface Health {
  status: string;
  extractor: string | null;
  db_viewer: boolean;
}

export interface DbTable {
  name: string;
  count: number;
  columns: string[];
  rows: unknown[][];
}
export interface DbOverview {
  engine: string;
  database: string;
  tables: DbTable[];
}
export interface QueryResult {
  columns: string[];
  rows: unknown[][];
  truncated: boolean;
  ms: number;
}
