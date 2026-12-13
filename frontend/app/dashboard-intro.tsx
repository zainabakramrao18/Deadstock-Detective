import type { CSSProperties } from "react";
import type { Page } from "./inventory";
import "./dashboard-intro.css";

const content = {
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

function Visual({ page }: { page: IntroPage }) {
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

export function DashboardIntro({ page }: { page: Page }) {
  if (!Object.hasOwn(content, page)) return null;
  const intro = page as IntroPage;
  return <section className="dashboard-intro" data-intro={intro} aria-labelledby="dashboard-intro-title">
    <div className="dashboard-intro-copy">
      <h2 id="dashboard-intro-title">{content[intro].title}</h2>
      <p>{content[intro].description}</p>
    </div>
    <div className="dashboard-intro-art" aria-hidden="true"><Visual page={intro} /></div>
  </section>;
}
