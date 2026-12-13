"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import {
  BellRing, BrainCircuit, ChartNoAxesCombined, CircleDollarSign, ClipboardCheck, FileSpreadsheet,
  GitBranch, Layers3, ListChecks, Package, Pause, Play, ScanSearch, Tags, TrendingUp, Upload,
  type LucideIcon,
} from "lucide-react";
import type { Page } from "./inventory";
import "./dashboard-intro.css";
import "./dashboard-intro-scenes.css";

const content = {
  risk: {
    title: "Find where inventory risk is building.",
    description: "Inspect flagged stock by product and store, then review the signals behind each risk score.",
  },
  forecast: {
    title: "Plan for the demand ahead.",
    description: "Compare forecast methods and inventory coverage across your selected horizon.",
  },
  warnings: {
    title: "Catch warning signs early.",
    description: "Review alerts for falling demand, excess inventory, and potential stockouts before deciding what to investigate.",
  },
  transfers: {
    title: "Move stock where it can sell.",
    description: "Compare suggested store-to-store transfers and review the highest-volume routes and destination capacity.",
  },
  actions: {
    title: "See which actions to take first.",
    description: "Review prioritized recommendations for transfers, markdowns, replenishment, and other follow-up.",
  },
  recovery: {
    title: "Explore how much value you can recover.",
    description: "Test discount and sell-through assumptions on an item to compare revenue, margin, and capital released.",
  },
  tracker: {
    title: "Follow actions through to completion.",
    description: "Assign an owner, set a deadline, and track approvals, progress, and outcomes.",
  },
  reports: {
    title: "Prepare insights to share.",
    description: "Create an executive PDF, Excel workbook, or CSV for your next inventory review.",
  },
  upload: {
    title: "Bring your own inventory into view.",
    description: "Import sales and inventory files, match the columns, and check validation results before analyzing them.",
  },
  ai: {
    title: "Spot stock likely to stall.",
    description: "Review predicted sales inactivity and adjust the watchlist threshold to focus on the products that need attention.",
  },
  segments: {
    title: "Group stock by value and demand.",
    description: "Use ABC–XYZ segments to decide which products to protect, monitor, or review for recovery.",
  },
  scenarios: {
    title: "Compare outcomes before you act.",
    description: "Adjust discount and sell-through assumptions to see how each strategy affects margin and the cost of stock still on hand.",
  },
  markdown: {
    title: "Find room for a markdown.",
    description: "Compare discount options and see how price, expected demand, and margin targets shape the recommendation.",
  },
  data: {
    title: "Explore the records behind the results.",
    description: "Inspect product and store records, compare fields, and export the inventory selection for further analysis.",
  },
} as const;

type IntroPage = keyof typeof content;

const movingIcons: Record<IntroPage, LucideIcon> = {
  risk: ScanSearch, forecast: TrendingUp, warnings: BellRing, transfers: Package,
  actions: ListChecks, recovery: CircleDollarSign, tracker: ClipboardCheck,
  reports: ChartNoAxesCombined, upload: Upload, ai: BrainCircuit, segments: Layers3,
  scenarios: GitBranch, markdown: Tags, data: FileSpreadsheet,
};

function Visual({ page }: { page: IntroPage }) {
  switch (page) {
    case "risk":
      return <div className="intro-diagram risk-scene">
        <div className="risk-grid">{Array.from({ length: 20 }, (_, index) => <i key={index} className={index === 7 ? "risk-flag" : undefined} />)}</div>
        <div className="risk-lens"><span /></div>
      </div>;
    case "forecast":
      return <div className="intro-diagram forecast-scene">
        <div className="forecast-axis" />
        <div className="forecast-path">
          <i /><i /><i /><i /><i /><i />
        </div>
        <div className="forecast-captions"><span>Sales history</span><span>Forecast</span></div>
      </div>;
    case "warnings":
      return <div className="intro-diagram warning-scene">
        <div className="warning-beacon"><i /><i /><b>!</b></div>
        <div className="warning-signals"><span>Demand</span><span>Coverage</span><span>Stockout</span></div>
      </div>;
    case "transfers":
      return <div className="intro-diagram transfer-scene">
        <div className="transfer-rail"><span /><span /><i /></div>
        <div className="transfer-store"><i /><span>Source</span></div>
        <div className="transfer-store"><i /><span>Destination</span></div>
      </div>;
    case "actions":
      return <div className="intro-diagram priority-scene">
        {["Transfer", "Markdown", "Replenish"].map((name, index) =>
          <div key={name} style={{ "--item": index } as CSSProperties}><span>{index + 1}</span>{name}<i /></div>)}
      </div>;
    case "recovery":
      return <div className="intro-diagram recovery-scene">
        <div className="recovery-baseline"><span>At risk</span><i /></div>
        <div className="recovery-divider"><i /></div>
        <div className="recovery-result"><span>Potential recovery</span><i /><b /></div>
      </div>;
    case "tracker":
      return <div className="intro-diagram tracker-scene">
        <div className="tracker-lanes">{["Pending", "In progress", "Complete"].map(name => <span key={name}>{name}</span>)}</div>
        <div className="tracker-ticket"><i /><i /><b /></div>
      </div>;
    case "reports":
      return <div className="intro-diagram center-scene">
        <div className="center-report"><b /><div><i /><i /><i /><i /></div></div>
        <div className="center-formats"><span>PDF</span><span>Excel</span><span>CSV</span></div>
      </div>;
    case "upload":
      return <div className="intro-diagram upload-scene">
        <div className="upload-sheets"><i /><i /></div>
        <div className="upload-tray" />
        <div className="upload-check" />
      </div>;
  }

  if (page === "ai") return <div className="intro-diagram prediction-visual">
    <div className="prediction-inputs">{[0, 1, 2].map(index => <span key={index} />)}</div>
    <div className="prediction-links"><i /><i /><i /></div>
    <div className="prediction-core"><i /><b /><span /></div>
    <div className="prediction-output"><i /><i /><i /><i /><i /></div>
  </div>;

  if (page === "segments") return <div className="intro-diagram segments-visual">
    <div className="segments-axis segments-axis-x"><span>X</span><span>Y</span><span>Z</span></div>
    <div className="segments-axis segments-axis-y"><span>A</span><span>B</span><span>C</span></div>
    <div className="segments-cells">{Array.from({ length: 9 }, (_, index) =>
      <i key={index} style={{ "--tile": index } as CSSProperties}><span /></i>)}</div>
  </div>;

  if (page === "scenarios") return <div className="intro-diagram scenarios-visual">
    <div className="scenarios-origin"><span />Inputs</div>
    <div className="scenarios-branches"><i /><i /><i /></div>
    <div className="scenarios-options">{["Baseline", "Scenario A", "Scenario B"].map((name, index) =>
      <div key={name} style={{ "--row": index } as CSSProperties}><span />{name}</div>)}</div>
  </div>;

  if (page === "markdown") return <div className="intro-diagram markdown-visual">
    <div className="markdown-line" />
    <div className="markdown-tags"><i><span /></i><i><span /></i><i><span /></i></div>
  </div>;

  return <div className="intro-diagram reports-visual">
    <div className="reports-sheet reports-sheet-back"><i /><i /><i /></div>
    <div className="reports-sheet reports-sheet-front">
      <b /><div>{[0, 1, 2, 3].map(index => <i key={index} style={{ "--row": index } as CSSProperties} />)}</div>
    </div>
    <div className="reports-export"><span /><i /></div>
  </div>;
}

export function DashboardIntro({ page, reduced }: { page: Page; reduced: boolean }) {
  const section = useRef<HTMLElement>(null);
  const [paused, setPaused] = useState(false);
  const [visible, setVisible] = useState(true);
  useEffect(() => {
    if (reduced || !section.current || !("IntersectionObserver" in window)) return;
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting));
    observer.observe(section.current);
    return () => observer.disconnect();
  }, [reduced]);

  if (!Object.hasOwn(content, page)) return null;
  const intro = page as IntroPage;
  const Icon = movingIcons[intro];

  return <section ref={section} className="dashboard-intro" data-intro={intro}
    data-animation-paused={paused || !visible || undefined} aria-labelledby="dashboard-intro-title">
    <div className="dashboard-intro-copy">
      <h2 id="dashboard-intro-title">{content[intro].title}</h2>
      <p>{content[intro].description}</p>
    </div>
    <div className="dashboard-intro-art">
      <div className="dashboard-intro-illustration" aria-hidden="true">
        <Visual page={intro} />
        <div className="intro-motion-track">
          <span className="intro-motion-icon"><Icon size={19} strokeWidth={1.8} /></span>
        </div>
      </div>
      {!reduced && <button type="button" className="intro-motion-button"
        aria-label={paused ? "Resume header animation" : "Pause header animation"}
        onClick={() => setPaused(value => !value)}>
        {paused ? <Play size={15} aria-hidden="true" /> : <Pause size={15} aria-hidden="true" />}
      </button>}
    </div>
  </section>;
}
