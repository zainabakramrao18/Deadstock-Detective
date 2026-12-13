import { useEffect, useState } from "react";

export const pages = {
  overview: "Executive Overview", risk: "Risk Detective", ai: "AI Predictions",
  forecast: "Demand Forecast", segments: "Inventory Segmentation", warnings: "Early Warning Center",
  transfers: "Transfer Optimizer", actions: "Action Center", recovery: "Recovery Lab",
  scenarios: "What-If Studio", markdown: "Markdown Optimizer", tracker: "Action Tracker",
  reports: "Report Center", upload: "Universal Upload", data: "Data & Reports",
} as const;

export type Page = keyof typeof pages;
export type Cell = string | number | boolean | null;
export type Row = Record<string, Cell>;
export type Query = Record<string, string | number | boolean | string[] | Row[] | undefined>;
export type Options = { stores: string[]; divisions: string[]; categories: string[]; risk: string[]; analysis_date: string };
export type Payload = {
  rows?: Row[]; total?: number; summary?: Row; chart?: Row[]; groups?: string[];
  risk?: Row[]; division?: Row[]; stores?: Row[]; date?: string; item?: Row;
  importance?: Row[]; threshold?: number;
  model?: { best_model: string; test_metrics: Row & { confusion_matrix: number[][] }; decision_threshold: number };
  accuracy?: { backtest_snapshots: number; backtest_records: number; results: Record<string, Row> };
  backtest?: Row[]; starting_capital?: number; levels?: number[]; sensitivity?: number[][];
  scenarios?: Row[]; alert_types?: string[];
};

export const label = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, char => char.toUpperCase());
export const amount = (value: number, decimals = 2) => Intl.NumberFormat("en", { maximumFractionDigits: decimals }).format(value);
export const show = (value: Cell | undefined) => value == null ? "—" : typeof value === "number" ? amount(value) : typeof value === "boolean" ? (value ? "Yes" : "No") : String(value);

export async function request(path: string, body: object | FormData, signal?: AbortSignal) {
  const form = body instanceof FormData;
  const result = await fetch("/v1/" + path, {
    method: "POST", headers: form ? undefined : { "Content-Type": "application/json" },
    body: form ? body : JSON.stringify(body), signal, cache: "no-store",
  });
  if (!result.ok) {
    const details = await result.json().catch(() => ({}));
    const message = typeof details.detail === "string" ? details.detail : result.status === 413
      ? "This request exceeds the server’s size limit." : "The inventory service returned HTTP " + result.status + ".";
    throw new Error(message);
  }
  return result;
}

export async function download(query: Query, extension: "csv" | "pdf" | "xlsx") {
  const result = await request("module", { ...query, download: extension });
  const filename = result.headers.get("content-disposition")?.match(/filename="([^"]+)"/)?.[1];
  save(await result.blob(), filename ?? ("deadstock-" + query.module + "." + extension));
}

export function save(blob: Blob, filename: string) {
  const href = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(href), 1000);
}

export function useModule<T = Payload>(query: Query | null, delay = 120) {
  const body = query ? JSON.stringify(query) : "";
  const [data, setData] = useState<T | null>(null);
  const [loaded, setLoaded] = useState("");
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!body) return;
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      try {
        const result = await request("module", JSON.parse(body), controller.signal);
        const payload = await result.json();
        if (!controller.signal.aborted) {
          setError("");
          setData(payload);
          setLoaded(body);
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setError((error as Error).message);
          setLoaded(body);
        }
      }
    }, delay);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [body, delay, attempt]);
  return {
    data: body && loaded === body && !error ? data : null,
    pending: Boolean(body && loaded !== body),
    error: body && loaded === body ? error : "",
    retry: () => { setLoaded(""); setAttempt(current => current + 1); },
  };
}
