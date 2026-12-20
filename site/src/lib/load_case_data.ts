import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { getCollection, type CollectionEntry } from "astro:content";

export type CaseStatus = "coming-next" | "in-progress" | "live";

export interface Headline {
  value: string | null;
  label: string;
}

export interface RunInfo {
  date?: string | null;
  command?: string | null;
  models?: string[];
  settings?: Record<string, string>;
}

export interface Bar {
  label: string;
  value: number;
  group?: "before" | "after" | null;
}

export interface DataTable {
  title: string;
  columns: string[];
  rows: (string | number)[][];
}

export interface CaseSummary {
  case_id: string;
  version: string;
  status: CaseStatus;
  headline: Headline;
  run: RunInfo;
  bars?: Bar[];
  tables?: DataTable[];
}

export interface CaseEntry {
  slug: string;
  caseNumber: number;
  title: string;
  onePain: string;
  summary: CaseSummary;
  entry: CollectionEntry<"cases">;
}

export const STATUS_LABELS: Record<CaseStatus, string> = {
  "coming-next": "Coming next",
  "in-progress": "In progress",
  live: "Live",
};

function readSummary(slug: string): CaseSummary {
  const url = new URL(`../../../cases/${slug}/results/summary.json`, import.meta.url);
  let text: string;
  try {
    text = readFileSync(fileURLToPath(url), "utf8");
  } catch {
    throw new Error(`Missing results file: cases/${slug}/results/summary.json`);
  }
  return JSON.parse(text) as CaseSummary;
}

export async function loadAllCases(): Promise<CaseEntry[]> {
  const entries = await getCollection("cases");
  const cases = entries.map((entry) => ({
    slug: entry.id,
    caseNumber: entry.data.case_number,
    title: entry.data.title,
    onePain: entry.data.one_line_pain,
    summary: readSummary(entry.id),
    entry,
  }));
  return cases.sort((a, b) => a.caseNumber - b.caseNumber);
}

export function caseLabel(caseNumber: number): string {
  return `Case ${String(caseNumber).padStart(2, "0")}`;
}
