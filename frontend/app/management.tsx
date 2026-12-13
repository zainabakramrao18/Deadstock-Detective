"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Check, Download, FileSpreadsheet, FileText, Plus, Upload } from "lucide-react";
import { download, label, request, save, show, useModule, type Query, type Row } from "./inventory";
import { Pick, ResourceState, Table } from "./modules";
import { Metrics } from "./visuals";
import { nextStatuses, statuses, type Action, type useActions } from "./account";

type Inspect = {
  columns: string[]; sheets: string[]; mapping: Record<string, string>;
  details: Row[]; quality: Record<string, unknown>;
};
type UploadResult = { dataset: string; summary: Row; validation: Record<string, unknown> & { warnings?: string[] }; notes: string[] };
type UploadFile = { file: File; info: Inspect; sheet: string };

function UploadSelector({ kind, current, select, failed }: {
  kind: "sales" | "inventory"; current?: UploadFile; select: (value?: UploadFile) => void; failed: (value: string) => void;
}) {
  const [pending, setPending] = useState(false);
  async function inspect(file: File, sheet = "") {
    setPending(true); failed("");
    try {
      if (file.size > 4_000_000) throw new Error("Choose a file smaller than 4 MB.");
      const form = new FormData();
      form.append("file", file); form.append("kind", kind); form.append("sheet", sheet);
      const result = await request("inspect", form);
      select({ file, info: await result.json() as Inspect, sheet });
    } catch (error) {
      select(); failed((error as Error).message);
    } finally { setPending(false); }
  }
  return <section className="panel upload-card"><h2>{label(kind)} file</h2>
    <label className="file-field"><Upload size={18} /><span>{current?.file.name ?? "Choose a CSV or XLSX"}</span>
      <input type="file" aria-label={label(kind) + " file"} accept=".csv,.xlsx" disabled={pending} onChange={event => {
        const file = event.target.files?.[0];
        if (file) void inspect(file);
      }} />
    </label>
    {pending && <p role="status">Inspecting {kind} file…</p>}
    {current && <>
      {current.info.sheets.length > 1 && <Pick name="Worksheet" options={current.info.sheets}
        value={current.sheet || current.info.sheets[0]} onChange={value => void inspect(current.file, value)} />}
      <dl className="facts">{Object.entries(current.info.quality).filter(([, value]) => ["number", "string"].includes(typeof value))
        .map(([key, value]) => <div key={key}><dt>{label(key)}</dt><dd>{String(value)}</dd></div>)}</dl>
      <details><summary>Detection confidence and data quality</summary><Table rows={current.info.details} />
        {Array.isArray(current.info.quality.column_details) && <Table rows={current.info.quality.column_details as Row[]} />}
      </details>
      <div className="mapping">{current.info.details.map(row => {
        const target = String(row["Required Field"]);
        return <Pick key={target} name={target} all="Unmapped" options={current.info.columns}
          value={current.info.mapping[target] ?? ""} onChange={value => {
            const mapping = { ...current.info.mapping };
            if (value) mapping[target] = value; else delete mapping[target];
            select({ ...current, info: { ...current.info, mapping } });
          }} />;
      })}</div>
    </>}
  </section>;
}

const flags = { dayfirst: "Read dates as day/month/year", positive_sales_only: "Sales file contains only non-return transactions",
  allow_open_ended: "Inventory snapshots remain valid until replaced", remove_sales_duplicates: "Remove duplicate sales rows",
  remove_inventory_duplicates: "Remove duplicate inventory rows" };

export function UploadWorkspace({ dataset, activate, restore }: {
  dataset: string; activate: (result: UploadResult, name: string) => void; restore: () => void;
}) {
  const [sales, setSales] = useState<UploadFile>();
  const [inventory, setInventory] = useState<UploadFile>();
  const [settings, setSettings] = useState<Record<string, boolean>>({});
  const [confirmed, confirm] = useState(false);
  const [result, setResult] = useState<UploadResult>();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!sales || !inventory || !confirmed) return;
    setError(""); setPending(true);
    try {
      if (sales.file.size + inventory.file.size > 4_000_000) throw new Error("The combined upload must be smaller than 4 MB.");
      const form = new FormData();
      form.append("sales", sales.file); form.append("inventory", inventory.file);
      form.append("options", JSON.stringify({ sales_mapping: sales.info.mapping, inventory_mapping: inventory.info.mapping,
        sales_sheet: sales.sheet, inventory_sheet: inventory.sheet, ...settings }));
      const response = await request("upload", form);
      const uploaded = await response.json() as UploadResult;
      setResult(uploaded);
      activate(uploaded, inventory.file.name);
    } catch (error) { setError((error as Error).message); }
    finally { setPending(false); }
  }
  return <>
    <section className="panel section-head"><p>Use two source files with at least 90 calendar days of sales history. Your uploaded inventory is held in this workspace session.</p>
      {dataset && <button onClick={() => { restore(); setResult(undefined); }}>Restore demo dataset</button>}</section>
    <form className="stack upload-form" onSubmit={submit}>
      <div className="charts upload-grid">
        <UploadSelector kind="sales" current={sales} select={value => { setSales(value); confirm(false); }} failed={setError} />
        <UploadSelector kind="inventory" current={inventory} select={value => { setInventory(value); confirm(false); }} failed={setError} />
      </div>
      <section className="panel upload-validation" aria-labelledby="upload-validation-title">
        <h2 id="upload-validation-title">Validation settings</h2>
        <div className="upload-validation-options">
          {Object.entries(flags).map(([key, text]) => <label className="check" key={key}>
            <input type="checkbox" checked={Boolean(settings[key])} onChange={event => setSettings(previous => ({ ...previous, [key]: event.target.checked }))} />{text}
          </label>)}
        </div>
        <label className="check upload-confirm"><input type="checkbox" checked={confirmed}
          onChange={event => confirm(event.target.checked)} />I verified the column mappings and date settings.</label>
      </section>
      <div className="upload-submit">
        {error && <p className="upload-error" role="alert">{error}</p>}
        <button className="primary" disabled={!sales || !inventory || !confirmed || pending} type="submit">
          {pending ? "Validating and analyzing…" : "Analyze uploaded inventory"}
        </button>
      </div>
    </form>
    {result && <section className="panel"><h2>Custom dataset activated</h2><Metrics values={result.summary} />
      <details><summary>Validation details</summary><Table rows={[Object.fromEntries(Object.entries(result.validation).filter(([key]) => key !== "warnings")) as Row]} />
        <ul>{[...(result.validation.warnings ?? []), ...result.notes].map((note, index) => <li key={index}>{note}</li>)}</ul></details>
    </section>}
  </>;
}

export function Reports({ base, actions }: { base: Query; actions: Action[] }) {
  const [company, setCompany] = useState("Retail Inventory Analysis");
  const [model, setModel] = useState(true);
  const [tracker, setTracker] = useState(false);
  const [complete, setComplete] = useState(false);
  const [pending, setPending] = useState("");
  const [error, setError] = useState("");
  const query = { ...base, module: "reports" };
  const resource = useModule(query);
  async function exportReport(extension: "pdf" | "xlsx" | "csv") {
    setPending(extension); setError("");
    try {
      await download(extension === "csv" ? { ...base, module: "data" } : {
        ...query, company, include_model: model, include_inventory: complete, tracked_actions: tracker ? actions.map(action => action.data) : [],
      }, extension);
    } catch (error) { setError((error as Error).message); }
    finally { setPending(""); }
  }
  return <>
    <section className="panel">
      <h2>Report settings</h2><div className="toolbar">
        <label className="field"><span>Company or report title</span><input maxLength={150} value={company} onChange={event => setCompany(event.target.value)} /></label>
        <label className="check"><input type="checkbox" checked={model} onChange={event => setModel(event.target.checked)} />Include historical model evaluation in Excel</label>
        <label className="check"><input type="checkbox" checked={complete} onChange={event => setComplete(event.target.checked)} />Include complete inventory sheet in Excel</label>
        <label className="check"><input type="checkbox" checked={tracker} onChange={event => setTracker(event.target.checked)} />Include tracked actions ({actions.length})</label>
      </div>
      <div className="button-row"><button disabled={Boolean(pending)} onClick={() => void exportReport("pdf")}><FileText size={16} />Executive PDF</button>
        <button disabled={Boolean(pending)} onClick={() => void exportReport("xlsx")}><FileSpreadsheet size={16} />Executive workbook</button>
        <button disabled={Boolean(pending)} onClick={() => void exportReport("csv")}><Download size={16} />Complete inventory CSV</button></div>
      {pending && <p role="status">Generating {pending.toUpperCase()}…</p>}{error && <p role="alert">{error}</p>}
    </section>
    <ResourceState {...resource} /><Metrics values={resource.data?.summary} />
  </>;
}

const trackerFields = [
  ["title", "Action", "text"], ["product_id", "Product ID", "text"], ["store_id", "Store ID", "text"],
  ["assigned_to", "Assigned to", "text"], ["due_date", "Deadline", "date"], ["note", "Update note", "text"],
  ["actual_units_sold", "Actual units sold", "number"], ["actual_revenue", "Actual revenue", "number"],
  ["actual_capital_released", "Actual inventory cost released", "number"],
] as const;

export function Tracker({ storage, signedIn, draft }: { storage: ReturnType<typeof useActions>; signedIn: boolean; draft: Row | null }) {
  const [editing, setEditing] = useState<Action | null>(null);
  const [form, setForm] = useState<Row | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [saved, setSaved] = useState<{ id: string; title: string; status: string } | null>(null);
  const today = new Date().toISOString().slice(0, 10);
  const overdue = (data: Row) => Boolean(data.due_date && String(data.due_date) < today && !["Completed", "Rejected"].includes(String(data.status)));
  const open = (row?: Row) => {
    setEditing(null); setError(""); setSaved(null);
    setForm({ title: row?.recommended_action ?? row?.suggested_action ?? "", product_id: row?.product_id ?? "",
      store_id: row?.store_id ?? "", status: "Pending", priority: "Medium", assigned_to: "", due_date: "", note: "",
      actual_units_sold: 0, actual_revenue: 0, actual_capital_released: 0 });
  };
  useEffect(() => { if (draft) open(draft); }, [draft]);
  const completed = storage.actions.filter(action => action.data.status === "Completed");
  const totals = { total_actions: storage.actions.length, completed_actions: completed.length,
    overdue_actions: storage.actions.filter(action => overdue(action.data)).length,
    completion_rate: storage.actions.length ? completed.length / storage.actions.length * 100 : 0,
    reported_revenue: completed.reduce((sum, action) => sum + Number(action.data.actual_revenue ?? 0), 0),
    reported_capital_release: completed.reduce((sum, action) => sum + Number(action.data.actual_capital_released ?? 0), 0) };
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!form || !String(form.title).trim()) return;
    setBusy(true); setError("");
    try {
      const title = String(form.title).trim();
      const id = await storage.write({ ...form, title }, editing ?? undefined);
      setSaved({ id, title, status: String(form.status) });
      setForm(null);
    }
    catch (error) { setError((error as Error).message); }
    finally { setBusy(false); }
  }
  return <>
    <section className="panel section-head"><p>{signedIn ? "Your actions are saved to your account for the active dataset." : "Guest actions stay in this tab for this session."}</p>
      <button className="primary" onClick={() => open()}><Plus size={16} />Create action</button></section>
    <ResourceState pending={storage.pending} error={storage.error} retry={storage.reload} />
    {saved && <p className="action-saved" role="status">
      <Check size={17} aria-hidden="true" /> Saved “{saved.title}” in {saved.status}.
    </p>}
    <Metrics values={totals} />
    <label className="check"><input type="checkbox" checked={overdueOnly} onChange={event => setOverdueOnly(event.target.checked)} />Show overdue actions</label>
    <div className="kanban">{statuses.map(status => {
      const actions = storage.actions.filter(action => action.data.status === status && (!overdueOnly || overdue(action.data)));
      return <section className="panel lane" key={status}><h2>{status} <small>{actions.length}</small></h2>
        {actions.map(action => <button key={action.id} className={action.id === saved?.id ? "action-arrived" : undefined}
          onClick={() => { setEditing(action); setForm({ ...action.data, note: "" }); setError(""); setSaved(null); }}>
          <strong>{show(action.data.title)}</strong><span>{show(action.data.priority)} · {show(action.data.assigned_to) || "Unassigned"}</span>
          {action.data.due_date && <span>{overdue(action.data) ? "Overdue · " : ""}{show(action.data.due_date)}</span>}
        </button>)}
      </section>;
    })}</div>
    {form && <section className="panel detail"><div className="section-head"><h2>{editing ? "Update action" : "Create action"}</h2>
      <button onClick={() => setForm(null)}>Close</button></div>
      <form onSubmit={submit}>
        <div className="toolbar">{trackerFields.map(([key, name, type]) => <label key={key} className="field"><span>{name}</span>
          <input type={type} required={key === "title"} maxLength={key === "note" ? 1500 : 150} min="0"
            step={key === "actual_units_sold" ? "1" : ".01"} value={String(form[key] ?? "")}
            onChange={event => setForm({ ...form, [key]: type === "number" ? Number(event.target.value) : event.target.value })} />
        </label>)}
        <Pick name="Status" value={String(form.status)} options={nextStatuses(editing ? String(editing.data.status) : undefined)}
          onChange={status => setForm({ ...form, status })} />
        <Pick name="Priority" value={String(form.priority)} options={["Low", "Medium", "High", "Critical"]}
          onChange={priority => setForm({ ...form, priority })} /></div>
        <button className="primary" disabled={busy || storage.pending}>{busy ? "Saving…" : "Save action"}</button>
        {error && <p role="alert">{error}</p>}
      </form>
      {editing && <section><h2>Action history</h2><Table rows={editing.history.map(item => ({ at: new Date(item.at).toLocaleString(),
        previous_status: item.from ?? "", status: item.status, note: item.note ?? "" }))} /></section>}
    </section>}
    {storage.actions.length > 0 && <button className="outline" onClick={() => save(new Blob([JSON.stringify(storage.actions, null, 2)],
      { type: "application/json" }), "action-history.json")}><Download size={16} />Export action history</button>}
  </>;
}
