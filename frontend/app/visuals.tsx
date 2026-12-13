"use client";

import { useContext, createContext, useEffect, useRef } from "react";
import { animate, motion, useMotionValue } from "motion/react";
import type { EChartsOption } from "echarts";
import { init, use, type ECharts } from "echarts/core";
import { BarChart, GaugeChart, HeatmapChart, PieChart, SankeyChart, TreemapChart } from "echarts/charts";
import { AriaComponent, GridComponent, LegendComponent, TooltipComponent, VisualMapComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import { amount, label, type Row } from "./inventory";

use([BarChart, GaugeChart, HeatmapChart, PieChart, SankeyChart, TreemapChart,
  AriaComponent, GridComponent, LegendComponent, TooltipComponent, VisualMapComponent, CanvasRenderer]);

export const Appearance = createContext({ accent: "#6355cf", dark: false, width: 24, reduced: false });
const palette = ["#c75474", "#d98e39", "#139c87", "#7894ac", "#e4b453", "#7867e5"];
export const riskColor: Record<string, string> = {
  "Potential Dead Stock": palette[0], "At Risk": palette[1],
  "Healthy": palette[2], "Needs Review": palette[3], "Slow Moving": palette[4],
};

export function Chart({ title, option }: { title: string; option: EChartsOption }) {
  const element = useRef<HTMLDivElement>(null);
  const instance = useRef<ECharts>(null);
  const { dark, accent, reduced } = useContext(Appearance);
  useEffect(() => {
    if (!element.current) return;
    const chart = init(element.current);
    instance.current = chart;
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(element.current);
    return () => { observer.disconnect(); chart.dispose(); instance.current = null; };
  }, []);
  useEffect(() => {
    const text = dark ? "#d0daec" : "#4b5870";
    instance.current?.setOption({
      color: [accent, ...palette], animation: !reduced, animationDuration: 550,
      textStyle: { color: text }, legend: { textStyle: { color: text } },
      aria: { enabled: true },
      ...option,
    }, { notMerge: true });
  }, [option, dark, accent, reduced]);
  return <section className="panel chart-card"><h2>{title}</h2>
    <div className="chart" ref={element} role="img" aria-label={title} />
  </section>;
}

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

export function Metrics({ values, keys }: { values?: Row; keys?: string[] }) {
  const { reduced } = useContext(Appearance);
  if (!values) return null;
  return <div className="metrics">{(keys ?? Object.keys(values).slice(0, 8)).map((key, index) => {
    if (!(key in values)) return null;
    const value = values[key];
    const unit = ["risk_percentage", "threshold", "average_probability", "average_discount",
      "break_even_discount", "assumed_sell_through", "completion_rate"].includes(key) ? "%" : "";
    return <motion.section className="panel metric" key={key} initial={reduced ? false : { opacity: 0, y: 7 }}
      animate={{ opacity: 1, y: 0 }} transition={{ delay: reduced ? 0 : index * .045 }}>
      <span>{label(key)}</span>
      <strong>{typeof value === "number" ? <Counter value={value} suffix={unit} /> : value ?? "—"}</strong>
    </motion.section>;
  })}</div>;
}
