"use client";

import { useState } from "react";
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, Download, ExternalLink } from "lucide-react";
import { amount, download, label, show, useModule, type Page, type Payload, type Query, type Row } from "./inventory";
import { Bar, Chart, Metrics, riskColor } from "./visuals";

const identifiers = ["product_id", "product_name", "store_id"];
const standard: Partial<Record<Page, string[]>> = {
  risk: [...identifiers, "risk_category", "risk_score", "capital_at_risk", "risk_reason"],
  ai: [...identifiers, "ml_inactivity_probability", "watchlist", "capital_tied_up"],
  forecast: [...identifiers, "forecast_demand", "forecast_status", "projected_excess_value", "suggested_replenishment_units"],
  segments: [...identifiers, "inventory_segment", "demand_variability", "capital_at_risk", "segment_strategy"],
  warnings: [...identifiers, "severity", "alert_type", "alert_reason", "suggested_action"],
  transfers: ["product_id", "product_name", "store_id", "target_store", "suggested_transfer_units", "transfer_inventory_value", "target_capacity_after"],
  actions: [...identifiers, "recommended_action", "priority_index", "suggested_discount_percent", "capital_at_risk", "recommendation_reason"],
  markdown: [...identifiers, "discount_percent", "units_sold", "revenue", "gross_profit", "capital_released"],
  data: [...identifiers, "division", "stock_on_hand", "capital_tied_up", "risk_category"],
};
const methodology: Partial<Record<Page, string>> = {
  risk: "Risk scores combine sales inactivity, inventory coverage, demand decline and inventory age. Flagged inventory cost is exposure, while realized loss depends on the outcome.",
  ai: "The pretrained Random Forest estimates 30-day recorded sales inactivity. Historical model scores are based on the original dataset.",
  forecast: "Projected demand uses recent sales history. Stockout and replenishment figures depend on the selected horizon and safety target.",
  segments: "ABC represents shares of estimated sales value. XYZ represents demand variability. Segments are calculated within the selected portfolio.",
  transfers: "Suggested stock movements use the original allocation and destination capacity. Eligible inventory cost is a redistribution estimate.",
  recovery: "Sell-through is a scenario assumption. Capital released is the cost basis of sold units.",
  scenarios: "Contribution includes the specified incremental unit expense. The reference assumes 0% discount and 30% sell-through.",
  markdown: "Campaign estimates use the selected elasticity, uplift and margin limits. Review assumptions before setting prices.",
  data: "The dataset combines product–store inventory and historical sales. Monetary amounts use source-dataset units. Blank values indicate unavailable measurements.",
};

function Field({ name, children }: { name: string; children: React.ReactNode }) {
  return <label className="field"><span>{name}</span>{children}</label>;
}
export function Pick({ name, options, value, onChange, all }: {
  name: string; options: string[]; value: string; onChange: (value: string) => void; all?: string;
}) {
  return <Field name={name}><select value={value} onChange={event => onChange(event.target.value)}>
    {all && <option value="">{all}</option>}
    {options.map(option => <option key={option}>{option}</option>)}
  </select></Field>;
}
function NumberField({ name, value, onChange, min = 0, max = 100, step = 1, slider = false }: {
  name: string; value: number; onChange: (value: number) => void; min?: number; max?: number; step?: number; slider?: boolean;
}) {
  return <Field name={slider ? name + " · " + value : name}>
    <input type={slider ? "range" : "number"} min={min} max={max} step={step} value={value}
      onChange={event => onChange(Math.min(max, Math.max(min, Number(event.target.value))))} />
  </Field>;
}
export function ResourceState({ pending, error, retry }: { pending: boolean; error: string; retry: () => void }) {
  if (error) return <section className="panel feedback" role="alert"><p>{error}</p><button onClick={retry}>Retry</button></section>;
  if (pending) return <section className="panel loading" role="status">Loading inventory data…<div /><div /><div /></section>;
  return null;
}

export function Table({ rows, columns, onSelect, sort, descending, onSort }: {
  rows: Row[]; columns?: string[]; onSelect?: (row: Row) => void; sort?: string;
  descending?: boolean; onSort?: (column: string) => void;
}) {
  if (!rows.length) return <p className="empty">No matching records.</p>;
  const fields = columns ?? Object.keys(rows[0]);
  return <div className="table-scroll" tabIndex={0} aria-label="Inventory table">
    <table><thead><tr>{fields.map(column => <th key={column}
      aria-sort={sort === column ? (descending ? "descending" : "ascending") : undefined}>
      {onSort ? <button type="button" onClick={() => onSort(column)}>
        {label(column)}{sort === column && (descending ? <ArrowDown size={13} /> : <ArrowUp size={13} />)}
      </button> : label(column)}</th>)}
      {onSelect && <th scope="col">Details</th>}</tr></thead>
      <tbody>{rows.map((row, index) => <tr key={index}>{fields.map(column => <td key={column}>
        <span title={show(row[column])} className={row[column] && riskColor[String(row[column])] ? "risk-label" : undefined}
          style={riskColor[String(row[column])] ? { "--risk": riskColor[String(row[column])] } as React.CSSProperties : undefined}>{show(row[column])}</span>
      </td>)}{onSelect && <td><button aria-label={"Inspect " + show(row.product_id) + " at " + show(row.store_id)} onClick={() => onSelect(row)}>
        <ExternalLink size={15} /></button></td>}</tr>)}</tbody></table>
  </div>;
}

function Controls({ page, values, update, data, risk }: {
  page: Page; values: Query; update: (changes: Query) => void; data?: Payload | null; risk: string[];
}) {
  const pick = (name: string, key: string, items: string[], fallback = "", all?: string) => <Pick
    name={name} options={items} value={String(values[key] ?? fallback)} all={all} onChange={value => update({ [key]: value })} />;
  const n = (name: string, key: string, value: number, max = 100, step = 1, slider = false, min = 0) =>
    <NumberField name={name} value={Number(values[key] ?? value)} min={min} max={max} step={step} slider={slider}
      onChange={value => update({ [key]: value })} />;
  const checkbox = (name: string, key: string) => <label className="check">
    <input type="checkbox" checked={Boolean(values[key])} onChange={event => update({ [key]: event.target.checked })} />{name}
  </label>;
  const scope = <Field name="Inventory scope"><select value={String(values.scope ?? "risk")} onChange={event => update({ scope: event.target.value })}>
    <option value="risk">At-risk inventory</option><option value="all">All filtered inventory</option>
  </select></Field>;
  const group = (name: string) => pick(name, "group", data?.groups ?? (values.group ? [String(values.group)] : []), "", "All");
  return <>
    {page === "risk" && <>{pick("Risk category", "group", risk, "", "All categories")}{n("Minimum risk score", "min_risk", 0, 100, 1, true)}</>}
    {page === "ai" && <>
      {pick("Threshold mode", "mode", ["aggressive", "balanced", "conservative", "custom"], "balanced")}
      {values.mode === "custom" && n("Probability cutoff (%)", "cutoff", 79, 100, 1, true)}
      {pick("Prediction view", "group", ["Watchlist"], "", "All predictions")}
    </>}
    {page === "forecast" && <>
      {pick("Forecast method", "method", ["Weighted Moving Average", "Simple 90-Day Average", "Last 30-Day Demand"], "Weighted Moving Average")}
      {n("Horizon (days)", "horizon", 30, 180, 1, false, 1)}{n("Safety stock (days)", "safety_days", 14, 120)}
      {group("Forecast status")}
    </>}
    {page === "segments" && group("Inventory segment")}
    {page === "warnings" && <>
      {group("Severity")}{pick("Alert type", "alert_type", data?.alert_types ?? (values.alert_type ? [String(values.alert_type)] : []), "", "All alert types")}{n("AI threshold (%)", "alert_ai", 79)}{n("Demand decline (%)", "decline", 50)}
      {n("Coverage threshold (days)", "coverage", 90, 3650)}{n("Stockout threshold (days)", "stockout_days", 7, 365)}
      {n("Exposure threshold", "exposure", 500, 1e9)}
    </>}
    {page === "transfers" && pick("Destination store", "destination", data?.groups ?? (values.destination ? [String(values.destination)] : []), "", "All destinations")}
    {page === "actions" && group("Recommended action")}
    {(page === "recovery" || page === "scenarios") && <>
      {page === "scenarios" && scope}
      {n("Discount (%)", "discount", 20, 100, 1, true)}{n("Sell-through (%)", "sell", 60, 100, 1, true)}
      {page === "scenarios" && n("Extra expense per unit", "expense", 0, 1e9, .01)}
    </>}
    {page === "markdown" && <>
      {scope}
      {pick("Optimization objective", "objective", ["Maximize Gross Profit", "Maximize Revenue", "Maximize Capital Release", "Maximize Inventory Clearance"], "Maximize Gross Profit")}
      {n("Maximum discount (%)", "max_discount", 50, 95, 1, true)}{n("Demand elasticity", "elasticity", 2, 20, .1)}
      {n("Minimum margin (%)", "margin", 0)}{n("Campaign uplift (%)", "uplift", 0, 500)}
      {checkbox("Allow discounts below cost", "below_cost")}
      {pick("Campaign view", "group", ["Campaign candidates"], "", "All results")}
    </>}
  </>;
}

function Visuals({ page, data }: { page: Page; data: Payload }) {
  const rows = data.chart ?? [];
  if (page === "overview") return <>
    <div className="charts">
      <Bar title="Financial exposure by division" rows={data.division ?? []} name="division" fields={["inventory_value", "capital_at_risk"]} />
      <Chart title="Inventory risk distribution" option={{
        tooltip: { trigger: "item" }, legend: { bottom: 0 },
        series: [{ type: "pie", radius: ["48%", "72%"], center: ["50%", "43%"], label: { show: false },
          data: (data.risk ?? []).map(row => ({ name: String(row.risk_category),
            value: Number(row.product_store_records), itemStyle: { color: riskColor[String(row.risk_category)] } })) }],
      }} />
    </div>
    <div className="charts">
      <Bar title="Largest store exposures" rows={(data.stores ?? []).slice(0, 8)} name="store_id" fields={["capital_at_risk"]} />
      <Chart title="Inventory cost by division" option={{
        tooltip: { trigger: "item" },
        series: [{ type: "treemap", roam: false, breadcrumb: { show: false }, data: (data.division ?? [])
          .map(row => ({ name: String(row.division), value: Number(row.inventory_value) })) }],
      }} />
    </div>
    <section className="panel"><h2>Executive briefing</h2>
      <p>{show(data.summary?.risk_percentage)}% of inventory cost is flagged for review.
        {data.stores?.[0] && <> {show(data.stores[0].store_id)} has the largest flagged cost in this selection.</>}</p></section>
  </>;
  if (page === "ai" && data.model) {
    const matrix = data.model.test_metrics.confusion_matrix;
    return <>
      <Metrics values={{ model: data.model.best_model, test_roc_auc: data.model.test_metrics.roc_auc,
        balanced_accuracy: Number(data.model.test_metrics.balanced_accuracy) * 100, threshold: data.threshold ?? 0 }} />
      <div className="charts">
        <Bar title="Model feature importance" rows={(data.importance ?? []).slice(0, 12)} name="feature"
          fields={[Object.keys(data.importance?.[0] ?? {}).find(key => key !== "feature") ?? "importance"]} />
        <Chart title="Historical test confusion matrix" option={{
          tooltip: {}, grid: { containLabel: true, bottom: 65, left: 10, right: 20, top: 16 },
          xAxis: { type: "category", data: ["Predicted active", "Predicted inactive"] },
          yAxis: { type: "category", data: ["Actual active", "Actual inactive"] },
          visualMap: { min: 0, max: Math.max(...matrix.flat(), 1), calculable: true, orient: "horizontal", left: "center", bottom: 0 },
          series: [{ type: "heatmap", data: matrix.flatMap((r, y) => r.map((value, x) => [x, y, value])), label: { show: true } }],
        }} />
      </div>
      <details className="panel"><summary>Historical model performance</summary>
        <dl className="facts">{Object.entries(data.model.test_metrics).filter(([key]) => key !== "confusion_matrix").map(([key, value]) =>
          <div key={key}><dt>{label(key)}</dt><dd>{show(Array.isArray(value) ? null : value)}</dd></div>)}</dl></details>
    </>;
  }
  if (page === "risk" && data.summary) return <div className="charts">
    <Bar title="Flagged inventory cost by risk classification" rows={rows} name="risk_category" fields={["sum"]} />
    <Chart title="Average inventory risk score" option={{
      series: [{ type: "gauge", min: 0, max: 100, progress: { show: true, width: 12 },
        axisLine: { lineStyle: { width: 12 } }, detail: { formatter: "{value} / 100", fontSize: 22 },
        data: [{ value: Math.round(Number(data.summary.average_risk_score ?? 0)) }] }],
    }} />
  </div>;
  if (page === "forecast") return <>
    <Bar title="Projected excess cost by forecast status" rows={rows} name="forecast_status" fields={["sum"]} />
    {data.accuracy && <section className="panel"><h2>Historical forecast backtest</h2>
      <p>{amount(data.accuracy.backtest_records, 0)} records across {data.accuracy.backtest_snapshots} snapshots.</p>
      <Table rows={Object.entries(data.accuracy.results).map(([method, values]) => ({ method, ...values }))} />
      {data.backtest && <Bar title="Actual and forecast sales by snapshot" rows={data.backtest}
        name="snapshot_date" fields={["actual_demand", "weighted_forecast", "average_forecast", "last_period_forecast"]} horizontal={false} />}
    </section>}
  </>;
  if (page === "segments") return <>
    <Chart title="ABC–XYZ matrix by inventory cost" option={{
      tooltip: {}, grid: { left: 45, right: 25, top: 16, bottom: 65 },
      xAxis: { type: "category", data: ["X", "Y", "Z"] }, yAxis: { type: "category", data: ["C", "B", "A"] },
      visualMap: { min: 0, max: Math.max(...rows.map(row => Number(row.inventory_value)), 1), left: "center", bottom: 0, orient: "horizontal", calculable: true },
      series: [{ type: "heatmap", label: { show: true, formatter: item => amount(Number((item.value as number[])[2]), 0) },
        data: rows.map(row => ["XYZ".indexOf(String(row.inventory_segment)[1]), "CBA".indexOf(String(row.inventory_segment)[0]), Number(row.inventory_value)]) }],
    }} />
    <section className="panel"><h2>Segment exposure</h2><Table rows={rows} /></section>
  </>;
  if (page === "transfers" && rows.length) {
    const sources = [...new Set(rows.map(row => String(row.store_id)))];
    const destinations = [...new Set(rows.map(row => String(row.target_store)))];
    return <Chart title="Highest-volume transfer routes" option={{
      tooltip: {},
      series: [{ type: "sankey", orient: "horizontal", nodeAlign: "left", layoutIterations: 0,
        left: 15, right: "23%", nodeGap: 8, lineStyle: { color: "gradient", opacity: .42, curveness: .55 },
        data: [...sources.map(name => ({ name: "From " + name })), ...destinations.map(name => ({ name: "To " + name }))],
        links: rows.map(row => ({ source: "From " + row.store_id, target: "To " + row.target_store, value: Number(row.suggested_transfer_units) })),
      }],
    }} />;
  }
  if (page === "scenarios" && data.sensitivity && data.levels && data.summary) {
    const max = Math.max(...data.sensitivity.map(row => Math.abs(row[2])), 1);
    const total = data.starting_capital ?? 0;
    const release = Number(data.summary.cost_released ?? 0);
    return <>
      <Bar title="Strategy comparison" rows={data.rows ?? []} name="strategy" fields={["revenue", "contribution", "cost_released"]} horizontal={false} />
      <div className="charts">
        <Chart title="Contribution sensitivity" option={{
          tooltip: { formatter: item => { const [x, y, value] = ((Array.isArray(item) ? item[0] : item).value as number[]); return "Discount " + x * 10 + "% · Sell-through " + y * 10 + "% · " + amount(value); } },
          xAxis: { type: "category", data: data.levels, name: "Discount %" }, yAxis: { type: "category", data: data.levels, name: "Sell-through %" },
          grid: { top: 38, right: 100, bottom: 65 },
          visualMap: { min: -max, max, orient: "horizontal", left: "center", bottom: 0, inRange: { color: ["#c75474", "#e4e8f1", "#139c87"] } },
          series: [{ type: "heatmap", data: data.sensitivity }],
        }} />
        <Chart title="Inventory capital bridge" option={{
          tooltip: { trigger: "axis" }, grid: { containLabel: true },
          xAxis: { type: "category", data: ["Starting cost", "Cost released", "Remaining"] }, yAxis: { type: "value" },
          series: [
            { type: "bar", stack: "bridge", itemStyle: { color: "transparent" }, silent: true, data: [0, total - release, 0] },
            { type: "bar", stack: "bridge", name: "Inventory cost", data: [total, 0, total - release] },
            { type: "bar", stack: "bridge", name: "Released cost", data: [0, release, 0] },
          ],
        }} />
      </div>
    </>;
  }
  if (page === "recovery" && data.rows?.length) return <Bar title="Recovery strategies by discount" rows={data.rows}
    name="discount_percent" fields={["revenue", "gross_profit", "capital_released"]} horizontal={false} />;
  if (rows.length) {
    const dimensions = { risk: "risk_category", warnings: "alert_type", actions: "recommended_action" };
    const dimension = dimensions[page as keyof typeof dimensions];
    if (dimension) return <Bar title={"Flagged cost by " + label(dimension).toLowerCase()} rows={rows.slice(0, 10)} name={dimension} fields={["sum"]} />;
  }
  return null;
}

export function Modules({ page, base, risks, target, onTrack }: {
  page: Page; base: Query; risks: string[]; target?: Row | null; onTrack: (row: Row) => void;
}) {
  const [settings, configure] = useState<Query>(target ? {
    ...(target.product_id ? { product: String(target.product_id), product_store: String(target.store_id ?? "") } : { search: String(target.risk_category ?? target.store_id ?? "") }),
  } : {});
  const [detail, setDetail] = useState<Row | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");
  const [allColumns, setAllColumns] = useState(false);
  const query = { ...base, ...settings, module: page, size: Number(settings.size ?? 25) };
  const { data, pending, error, retry } = useModule(query);
  const recoveryOptions = useModule<Payload>(page === "recovery" ? { ...base, module: "risk", search: settings.search, size: 75 } : null);
  const update = (changes: Query) => configure(current => ({ ...current, page: 0, ...changes }));
  const runExport = async () => {
    setExporting(true); setExportError("");
    try { await download(query, "csv"); } catch (error) { setExportError((error as Error).message); }
    finally { setExporting(false); }
  };
  const p = Number(settings.page ?? 0);
  const number = Number(data?.total ?? 0);
  return <>
    {page === "overview" && <section className="hero"><div><h2>Inventory performance at a glance</h2>
      <p>Track inventory health, sales inactivity and working capital across your stores.</p></div><div className="radar" aria-hidden="true" /></section>}
    {page !== "overview" && <section className="panel toolbar">
      {!["scenarios"].includes(page) && <Field name={page === "recovery" ? "Find inventory to simulate" : "Find a product, store or risk"}>
        <input type="search" maxLength={150} value={String(settings.search ?? "")}
          onChange={event => update({ search: event.target.value, product: "", product_store: "" })} placeholder="Search inventory" />
      </Field>}
      {page === "recovery" && <Field name="Product and store"><select
        value={settings.product ? String(settings.product) + "|" + String(settings.product_store) : ""}
        onChange={event => { const [product = "", store = ""] = event.target.value.split("|"); update({ product, product_store: store }); }}>
        <option value="">Highest-priority match</option>
        {(recoveryOptions.data?.rows ?? []).map(row => <option value={row.product_id + "|" + row.store_id} key={row.product_id + "|" + row.store_id}>{row.product_id} · {row.store_id} · {row.product_name}</option>)}
      </select></Field>}
      <Controls page={page} values={settings} update={update} data={data} risk={risks} />
      {Boolean(settings.product) && <button onClick={() => update({ product: "", product_store: "" })}>Clear selected product</button>}
    </section>}
    {methodology[page] && <p className="methodology">{methodology[page]}</p>}
    <ResourceState pending={pending} error={error} retry={retry} />
    {data && <>
      <Metrics values={data.summary} keys={page === "overview"
        ? ["total_inventory_value", "capital_at_risk", "risk_percentage", "total_products", "total_stores", "total_units", "average_risk_score", "dead_stock_records"]
        : page === "recovery" ? ["revenue", "gross_profit", "capital_released", "remaining_capital", "units_sold", "remaining_units", "discounted_price", "break_even_discount"] : undefined} />
      {data.item && <section className="panel"><h2>{show(data.item.product_name)}</h2>
        <p>{show(data.item.product_id)} · {show(data.item.store_id)} · {show(data.item.stock_on_hand)} units in stock</p>
        {Boolean(data.summary?.below_cost) && <p role="status">The simulated price is below unit cost.</p>}
      </section>}
      {number === 0 && <section className="panel"><p>No records match the current settings.</p></section>}
      {(number > 0 || data.model) && <Visuals page={page} data={data} />}
      {data.scenarios?.length ? <section className="panel"><h2>Discount alternatives for selected inventory</h2>
        <Table rows={data.scenarios} columns={["discount_percent", "units_sold", "revenue", "gross_profit", "capital_released", "feasible"]} /></section> : null}
      {page !== "overview" && number > 0 && <section className="panel">
        <div className="section-head">
          <h2>{page === "recovery" || page === "scenarios" ? "Strategy results" : "Inventory records"}</h2>
          <div className="button-row">
            {page === "data" && <button onClick={() => setAllColumns(!allColumns)}>{allColumns ? "Key columns" : "All columns"}</button>}
            <button disabled={exporting} onClick={runExport}><Download size={16} />{exporting ? "Preparing…" : "Export CSV"}</button>
          </div>
        </div>
        {exportError && <p role="alert">{exportError}</p>}
        <Table rows={data.rows ?? []} columns={allColumns ? undefined : standard[page]}
          sort={String(settings.sort ?? "")} descending={Boolean(settings.descending ?? true)}
          onSelect={standard[page] ? setDetail : undefined}
          onSort={column => update({ sort: column, descending: settings.sort === column ? !Boolean(settings.descending ?? true) : true })} />
        <div className="pagination">
          <span>{amount(p * query.size + 1, 0)}–{amount(Math.min(number, (p + 1) * query.size), 0)} of {amount(number, 0)}</span>
          <button aria-label="Previous page" disabled={p === 0} onClick={() => update({ page: p - 1 })}><ChevronLeft size={18} /></button>
          <button aria-label="Next page" disabled={(p + 1) * query.size >= number} onClick={() => update({ page: p + 1 })}><ChevronRight size={18} /></button>
          {number > 25 && <Pick name="Rows per page" value={String(query.size)} options={["25", "50", "100"]} onChange={size => update({ size: Number(size) })} />}
        </div>
      </section>}
    </>}
    {detail && <section className="panel detail">
      <div className="section-head"><h2>{detail.product_name ?? detail.product_id}</h2><button onClick={() => setDetail(null)}>Close details</button></div>
      <dl className="facts">{Object.entries(detail).map(([key, value]) => <div key={key}><dt>{label(key)}</dt><dd>{show(value)}</dd></div>)}</dl>
      <div className="button-row">{detail.product_id && <button className="primary" onClick={() => onTrack(detail)}>Track this action</button>}
        {page === "markdown" && <button onClick={() => { update({ product: String(detail.product_id), product_store: String(detail.store_id) }); setDetail(null); }}>Compare discount alternatives</button>}
      </div>
    </section>}
  </>;
}
