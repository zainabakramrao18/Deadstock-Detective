"use client";

import { useContext, createContext, memo, useEffect, useRef, useState, type CSSProperties } from "react";
import { animate, motion, useMotionValue } from "motion/react";
import type { EChartsOption } from "echarts";
import { init, use, type ECharts } from "echarts/core";
import { BarChart, HeatmapChart, PieChart, SankeyChart, TreemapChart } from "echarts/charts";
import { AriaComponent, GridComponent, LegendComponent, TooltipComponent, VisualMapComponent } from "echarts/components";
import { CanvasRenderer, SVGRenderer } from "echarts/renderers";
import { amount, label, type Row } from "./inventory";

use([BarChart, HeatmapChart, PieChart, SankeyChart, TreemapChart,
  AriaComponent, GridComponent, LegendComponent, TooltipComponent, VisualMapComponent, CanvasRenderer, SVGRenderer]);

export const Appearance = createContext({ accent: "#6355cf", dark: false, width: 24, reduced: false });
const palette = ["#c75474", "#d98e39", "#139c87", "#7894ac", "#e4b453", "#7867e5"];
export const riskColor: Record<string, string> = {
  "Potential Dead Stock": palette[0], "At Risk": palette[1],
  "Healthy": palette[2], "Needs Review": palette[3], "Slow Moving": palette[4],
};

export function useRevealOnScreen<T extends HTMLElement>() {
  const element = useRef<T>(null);
  const [entered, setEntered] = useState(false);
  const { reduced } = useContext(Appearance);
  useEffect(() => {
    if (reduced || entered || !element.current) return;
    if (!("IntersectionObserver" in window)) {
      setEntered(true);
      return;
    }
    const observer = new IntersectionObserver(entries => {
      if (!entries.some(entry => entry.isIntersecting)) return;
      setEntered(true);
      observer.disconnect();
    }, { threshold: 0, rootMargin: "0px 0px -48px 0px" });
    observer.observe(element.current);
    return () => observer.disconnect();
  }, [entered, reduced]);
  return { element, entered: entered && !reduced };
}

export function Chart({ title, option, renderer = "canvas", height, labels }: {
  title: string; option: EChartsOption; renderer?: "canvas" | "svg"; height?: number;
  labels?: [string, string];
}) {
  const element = useRef<HTMLDivElement>(null);
  const instance = useRef<ECharts>(null);
  const reveal = useRevealOnScreen<HTMLElement>();
  const { dark, accent, reduced } = useContext(Appearance);
  useEffect(() => {
    if (!element.current) return;
    const chart = init(element.current, undefined, { renderer });
    instance.current = chart;
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(element.current);
    return () => { observer.disconnect(); chart.dispose(); instance.current = null; };
  }, [renderer]);
  useEffect(() => {
    const text = dark ? "#d0daec" : "#4b5870";
    instance.current?.setOption({
      color: [accent, ...palette], animation: !reduced, animationDuration: 700,
      animationEasing: "cubicOut", animationDurationUpdate: 320,
      textStyle: { color: text }, legend: { textStyle: { color: text } },
      aria: { enabled: true },
      ...option,
    }, { notMerge: true });
  }, [option, renderer, dark, accent, reduced]);
  return <section ref={reveal.element} className="panel chart-card"
    data-chart-reveal={reveal.entered ? (labels ? "flow" : "plot") : undefined}><h2>{title}</h2>
    {labels && <div className="chart-columns" aria-hidden="true"><span>{labels[0]}</span><span>{labels[1]}</span></div>}
    <div className="chart-stage">
      <div className="chart" style={height === undefined ? undefined : { height }} ref={element} role="img" aria-label={title} />
    </div>
  </section>;
}

export function InventoryRiskGauge({ value }: { value: number }) {
  const score = Math.max(0, Math.min(100, Math.round(value)));
  const valid = Number.isFinite(score);
  const reveal = useRevealOnScreen<HTMLElement>();

  return <section className="panel chart-card risk-gauge-card" ref={reveal.element}
    data-gauge-reveal={reveal.entered || undefined}>
    <h2 id="average-risk-title">Average inventory risk score</h2>
    <div className="risk-gauge" role={valid ? "meter" : undefined} aria-labelledby="average-risk-title"
      aria-valuemin={valid ? 0 : undefined} aria-valuemax={valid ? 100 : undefined}
      aria-valuenow={valid ? score : undefined} style={{ "--risk-angle": `${valid ? score * 1.8 : 0}deg` } as CSSProperties}>
      <div className="risk-gauge-arc" aria-hidden="true">
        {valid && <><i className="risk-gauge-fill" /><i className="risk-gauge-needle" /></>}
      </div>
      <div className="risk-gauge-ticks" aria-hidden="true"><span>0</span><span>100</span></div>
      <p className="risk-gauge-value" aria-hidden={valid || undefined}>{valid ? <><strong>{score}</strong><span> / 100</span></> : "No score available"}</p>
    </div>
  </section>;
}

export const TransferRoutes = memo(function TransferRoutes({ rows }: { rows: Row[] }) {
  const { accent, dark } = useContext(Appearance);
  const sources = [...new Set(rows.map(row => String(row.store_id)))];
  const destinations = [...new Set(rows.map(row => String(row.target_store)))];
  const height = Math.max(265, Math.max(sources.length, destinations.length) * 24);
  const ink = dark ? "#e5edf8" : "#233551";
  const destinationColor = dark ? "#55ceb8" : "#138577";
  const option: EChartsOption = {
    tooltip: { renderMode: "richText", confine: true },
    series: [{
      type: "sankey", orient: "horizontal", nodeAlign: "justify", layoutIterations: 24,
      left: 88, right: 88, top: 10, bottom: 12, nodeWidth: 10, nodeGap: 20, draggable: false,
      label: {
        formatter: item => item.name.slice(item.name.indexOf(" ") + 1),
        color: ink, fontFamily: 'system-ui, "Segoe UI", sans-serif', fontSize: 13,
        fontWeight: 650, distance: 8, width: 76, overflow: "truncate",
      },
      lineStyle: { color: "gradient", opacity: .44, curveness: .48 },
      emphasis: { focus: "adjacency", lineStyle: { opacity: .84 } },
      blur: { lineStyle: { opacity: .13 } },
      data: [
        ...sources.map(store => ({ name: "From " + store, itemStyle: { color: accent },
          label: { position: "left" as const } })),
        ...destinations.map(store => ({ name: "To " + store, itemStyle: { color: destinationColor },
          label: { position: "right" as const } })),
      ],
      links: rows.map(row => ({
        source: "From " + row.store_id, target: "To " + row.target_store,
        value: Number(row.suggested_transfer_units),
      })),
    }],
  };
  return <Chart title="Highest-volume transfer routes" option={option} renderer="svg" height={height}
    labels={["Source stores", "Destination stores"]} />;
});

export function Bar({ title, rows, name, fields, horizontal = true }: {
  title: string; rows: Row[]; name: string; fields: string[]; horizontal?: boolean;
}) {
  const { width, dark } = useContext(Appearance);
  const category = { type: "category" as const, data: rows.map(row => String(row[name] ?? "Unknown")),
    axisLabel: { width: 118, overflow: "truncate" as const }, inverse: horizontal };
  const values = { type: "value" as const, splitLine: { lineStyle: { color: dark ? "#344457" : "#e7edf5" } } };
  return <Chart title={title} option={{
    tooltip: { trigger: "axis", renderMode: "richText" },
    legend: fields.length > 1 ? { top: 0 } : undefined,
    grid: { containLabel: true, left: 8, right: 24, bottom: 8, top: 40 },
    xAxis: horizontal ? values : category, yAxis: horizontal ? category : values,
    series: fields.map(field => ({
      name: field === "sum" ? "Flagged inventory cost" : label(field), type: "bar", barMaxWidth: width,
      itemStyle: { borderRadius: horizontal ? [0, 5, 5, 0] : [5, 5, 0, 0] },
      data: rows.map(row => ({ value: Number(row[field] ?? 0),
        itemStyle: { color: riskColor[String(row[name])] } })),
    })),
  }} />;
}

function Counter({ value, suffix }: { value: number; suffix: string }) {
  const { reduced } = useContext(Appearance);
  const text = useRef<HTMLSpanElement>(null);
  const animation = useMotionValue(0);
  useEffect(() => {
    if (!text.current) return;
    const node = text.current;
    if (reduced) { animation.set(value); node.textContent = amount(value) + suffix; return; }
    const controls = animate(animation, value, {
      duration: .55, onUpdate: number => { node.textContent = amount(number) + suffix; },
    });
    return () => controls.stop();
  }, [value, suffix, reduced, animation]);
  return <span ref={text}>{amount(value)}{suffix}</span>;
}

export function Metrics({ values, keys, pkrKeys }: { values?: Row; keys?: string[]; pkrKeys?: string[] }) {
  const { reduced } = useContext(Appearance);
  if (!values) return null;
  return <div className="metrics">{(keys ?? Object.keys(values).slice(0, 8)).map((key, index) => {
    if (!(key in values)) return null;
    const value = values[key];
    const unit = ["risk_percentage", "threshold", "average_probability", "average_discount",
      "break_even_discount", "assumed_sell_through", "completion_rate"].includes(key) ? "%" : "";
    return <motion.section className="panel metric" key={key} initial={reduced ? false : { opacity: 0, y: 10, scale: .985 }}
      animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: reduced ? 0 : .36, delay: reduced ? 0 : index * .045, ease: "easeOut" }}>
      <span>{label(key)}</span>
      <strong>{typeof value === "number" ? <>
        {pkrKeys?.includes(key) && <><span className="metric-currency">PKR</span>{" "}</>}
        <Counter value={value} suffix={unit} />
      </> : value ?? "—"}</strong>
    </motion.section>;
  })}</div>;
}
