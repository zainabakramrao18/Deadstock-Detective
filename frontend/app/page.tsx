"use client";

import { useEffect, useMemo, useState, type CSSProperties, type FormEvent } from "react";
import { WarehouseHero } from "./warehouse-hero";
import { DashboardIntro } from "./dashboard-intro";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  ArrowLeftRight, Bell, Brain, ChartNoAxesCombined, ClipboardList, FileText, LayoutDashboard,
  Layers, LogIn, Menu, MessageCircle, Moon, PackageSearch, Search, Send, Settings, ShieldAlert, Sun, Upload, X,
} from "lucide-react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { pages, request, useModule, type Options, type Page, type Payload, type Query, type Row } from "./inventory";
import { Modules, Pick } from "./modules";
import { Reports, Tracker, UploadWorkspace } from "./management";
import { supabase, useAccount, useActions } from "./account";
import { Appearance } from "./visuals";

const groups: [string, Page[]][] = [
  ["Workspace", ["overview", "risk"]],
  ["Intelligence", ["ai", "forecast", "segments", "warnings"]],
  ["Recovery", ["transfers", "actions", "recovery", "scenarios", "markdown"]],
  ["Management", ["tracker", "reports", "upload", "data"]],
];
const icons = {
  overview: LayoutDashboard, risk: ShieldAlert, ai: Brain, forecast: ChartNoAxesCombined,
  segments: Layers, warnings: Bell, transfers: ArrowLeftRight, actions: ClipboardList,
  recovery: ChartNoAxesCombined, scenarios: ChartNoAxesCombined, markdown: ChartNoAxesCombined,
  tracker: ClipboardList, reports: FileText, upload: Upload, data: Layers,
};
const accents = [
  ["Indigo", "#6355cf"], ["Ocean", "#315c9b"], ["Teal", "#16847b"], ["Orchid", "#9333ea"], ["Blue", "#2563eb"],
];
const defaults = { accent: accents[0][1], dark: false, width: 24, reduced: false };
const suggestions = ["What is the capital at risk?", "Which store has the highest risk?", "Show transfer opportunities", "Give me an executive summary"];
type Preference = typeof defaults;
type ChatMessage = { from: "user" | "assistant"; text: string };

function normalizePreference(value: Partial<Preference>): Preference {
  return {
    accent: accents.some(([, color]) => color === value.accent) ? value.accent! : defaults.accent,
    dark: value.dark === true, reduced: value.reduced === true,
    width: typeof value.width === "number" && Number.isFinite(value.width) ? Math.max(10, Math.min(42, value.width)) : 24,
  };
}

function Sidebar({ page, navigate, open }: { page: Page; navigate: (page: Page) => void; open: boolean }) {
  return <aside className={open ? "sidebar open" : "sidebar"} id="workspace-menu">
    <button className="brand" onClick={() => navigate("overview")}><PackageSearch size={27} /><span>DeadStock Detective</span></button>
    <nav aria-label="Dashboards">{groups.map(([name, items]) => <section key={name}><div className="group">{name}</div>
      {items.map(key => {
        const Icon = icons[key];
        return <button className={page === key ? "nav active" : "nav"} key={key} aria-current={page === key ? "page" : undefined} onClick={() => navigate(key)}>
          <Icon size={17} />{pages[key]}</button>;
      })}
    </section>)}</nav>
  </aside>;
}

function SearchBox({ base, options, navigate }: {
  base: Query; options?: Options | null; navigate: (page: Page, target?: Row) => void;
}) {
  const [term, setTerm] = useState("");
  const query = term.trim().toLowerCase();
  const resource = useModule<Payload>(query.length >= 2 ? { ...base, module: "search", search: query } : null, 180);
  const pageMatches = Object.entries(pages).filter(([, title]) => title.toLowerCase().includes(query)).slice(0, 5);
  const stores = options?.stores.filter(store => store.toLowerCase().includes(query)).slice(0, 3) ?? [];
  const risks = options?.risk.filter(risk => risk.toLowerCase().includes(query)).slice(0, 3) ?? [];
  const choose = (page: Page, target?: Row) => { setTerm(""); navigate(page, target); };
  return <div className="search" onKeyDown={event => {
    if (event.key === "Escape") setTerm("");
    if (event.key === "Enter" && query) {
      if (pageMatches.length === 1) choose(pageMatches[0][0] as Page);
      else if (resource.data?.rows?.length === 1) choose("risk", resource.data.rows[0]);
    }
  }}>
    <Search size={18} /><input aria-label="Search workspace" placeholder="Search products, stores or dashboards" type="search"
      value={term} maxLength={150} onChange={event => setTerm(event.target.value)} />
    {query && <div className="results" aria-label="Search suggestions">
      {pageMatches.map(([key, title]) => <button key={key} onClick={() => choose(key as Page)}>{title}<small>Dashboard</small></button>)}
      {stores.map(store => <button key={store} onClick={() => choose("risk", { store_id: store })}>{store}<small>Store</small></button>)}
      {risks.map(risk => <button key={risk} onClick={() => choose("risk", { risk_category: risk })}>{risk}<small>Risk category</small></button>)}
      {resource.data?.rows?.map((row, index) => <button key={index} onClick={() => choose("risk", row)}>
        <span>{row.product_name}</span><small>{row.product_id} · {row.store_id}</small></button>)}
      {resource.pending && <p role="status">Searching inventory…</p>}
      {!resource.pending && !pageMatches.length && !stores.length && !risks.length && !resource.data?.rows?.length &&
        <p>{resource.error || "No matches found."}</p>}
    </div>}
  </div>;
}

function Copilot({ open, onClose, base, reduced }: { open: boolean; onClose: () => void; base: Query; reduced: boolean }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState(false);
  async function ask(value: string) {
    const text = value.trim();
    if (!text || pending) return;
    setMessages(previous => [...previous, { from: "user", text }]);
    setQuestion(""); setPending(true);
    try {
      const result = await request("module", { ...base, module: "copilot", question: text });
      const payload = await result.json() as { answer: string };
      setMessages(previous => [...previous, { from: "assistant", text: payload.answer }]);
    } catch (error) {
      setMessages(previous => [...previous, { from: "assistant", text: (error as Error).message }]);
    } finally { setPending(false); }
  }
  const submit = (event: FormEvent) => { event.preventDefault(); void ask(question); };
  return <AnimatePresence>{open && <motion.section className="panel chatpanel" aria-label="Inventory assistant"
    initial={reduced ? false : { opacity: 0, y: 17 }} animate={{ opacity: 1, y: 0 }} exit={reduced ? {} : { opacity: 0, y: 17 }}>
    <div className="section-head"><h2>Inventory assistant</h2><button aria-label="Close inventory assistant" onClick={onClose}><X size={18} /></button></div>
    <p className="methodology">Rule-based answers use the active inventory and workspace filters.</p>
    <div className="chat-log" role="log" aria-live="polite">
      {messages.map((message, index) => <div key={index} className={"message " + message.from}>
        {message.from === "assistant" ? <Markdown remarkPlugins={[remarkGfm]}>{message.text}</Markdown> : message.text}
      </div>)}
      {pending && <p>Checking inventory…</p>}
    </div>
    {!messages.length && <div className="suggestions">{suggestions.map(text => <button key={text} onClick={() => void ask(text)}>{text}</button>)}</div>}
    <form onSubmit={submit}><input aria-label="Ask the inventory assistant" placeholder="Ask about your inventory" maxLength={500}
      value={question} onChange={event => setQuestion(event.target.value)} />
      <button className="primary" aria-label="Send question" disabled={pending || !question.trim()}><Send size={17} /></button></form>
    {messages.length > 0 && <button disabled={pending} onClick={() => setMessages([])}>Clear conversation</button>}
  </motion.section>}</AnimatePresence>;
}

function Login({ dismiss }: { dismiss: () => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function signIn() {
    if (!supabase) return;
    setBusy(true); setError("");
    const result = await supabase.auth.signInWithOAuth({
      provider: "google", options: { redirectTo: window.location.origin + "/" },
    });
    if (result.error) { setError(result.error.message); setBusy(false); }
  }
  return <section className="panel login-panel"><PackageSearch size={36} /><h1>Connect your account</h1>
    <p>Sign in to save action history and preferences to your account.</p>
    {supabase ? <button className="primary" onClick={() => void signIn()} disabled={busy}>{busy ? "Opening Google…" : "Continue with Google"}</button>
      : <p role="status">Google sign-in is awaiting workspace configuration.</p>}
    {error && <p role="alert">{error}</p>}<button onClick={dismiss}>Continue as guest</button>
  </section>;
}

export default function Home() {
  const [page, setPage] = useState<Page>("overview");
  const [target, setTarget] = useState<Row | null>(null);
  const [targetKey, setTargetKey] = useState(0);
  const [draft, setDraft] = useState<Row | null>(null);
  const [preference, setPreference] = useState<Preference>(defaults);
  const [preferenceReady, setPreferenceReady] = useState(false);
  const [prefSync, setPrefSync] = useState<string | null>(null);
  const [nav, setNav] = useState(true);
  const [panel, setPanel] = useState<"" | "settings" | "alerts" | "account" | "login">("");
  const [chat, setChat] = useState(false);
  const [dataset, setDataset] = useState({ token: "", key: "demo", name: "Demo inventory" });
  const [filters, setFilters] = useState({ store: "", division: "", category: "" });
  const [authError, setAuthError] = useState("");
  const reduced = Boolean(useReducedMotion()) || preference.reduced;
  const { user, ready } = useAccount();
  const actionStore = useActions(dataset.key, user, ready);
  const base = useMemo<Query>(() => ({ dataset: dataset.token || undefined,
    stores: filters.store ? [filters.store] : [], divisions: filters.division ? [filters.division] : [], category: filters.category,
  }), [dataset.token, filters]);
  const options = useModule<Options>({ module: "options", dataset: dataset.token || undefined });
  const alerts = useModule<Payload>(panel === "alerts" ? { ...base, module: "warnings", size: 5 } : null);

  useEffect(() => {
    const fromLocation = () => {
      const hash = location.hash.slice(1) as Page;
      setPage(Object.hasOwn(pages, hash) ? hash : "overview");
      setTarget(null);
    };
    fromLocation();
    if (window.matchMedia("(max-width: 800px)").matches) setNav(false);
    window.addEventListener("popstate", fromLocation);
    try { setPreference(normalizePreference(JSON.parse(localStorage.getItem("deadstock-appearance") ?? "{}"))); } catch {}
    setPreferenceReady(true);
    return () => window.removeEventListener("popstate", fromLocation);
  }, []);
  useEffect(() => {
    if (!supabase || !user) { setPrefSync(null); return; }
    let live = true;
    supabase.from("workspace_preferences").select("data").eq("user_id", user.id).maybeSingle().then(({ data, error }) => {
      if (!live) return;
      if (error) setAuthError(error.message);
      else {
        if (data) setPreference(normalizePreference(data.data));
        setPrefSync(user.id);
      }
    });
    return () => { live = false; };
  }, [user]);
  useEffect(() => {
    if (!preferenceReady) return;
    try { localStorage.setItem("deadstock-appearance", JSON.stringify(preference)); } catch {}
    if (!supabase || !user || prefSync !== user.id) return;
    const client = supabase, userId = user.id;
    const timer = window.setTimeout(() => {
      client.from("workspace_preferences").upsert({ user_id: userId, data: preference })
        .then(({ error }) => { if (error) setAuthError(error.message); });
    }, 400);
    return () => clearTimeout(timer);
  }, [preference, preferenceReady, prefSync, user]);

  function navigate(next: Page, row?: Row) {
    setPage(next); setTarget(row ?? null); setTargetKey(value => value + 1); setPanel("");
    if (next !== "tracker") setDraft(null);
    if (window.matchMedia("(max-width: 800px)").matches) setNav(false);
    if (location.hash !== "#" + next) history.pushState(null, "", "#" + next);
    window.scrollTo({ top: 0, behavior: "instant" });
  }
  function clearDataset() {
    setDataset({ token: "", key: "demo", name: "Demo inventory" }); setFilters({ store: "", division: "", category: "" });
    setTarget(null); setTargetKey(value => value + 1); setDraft(null);
  }
  async function activate(result: { dataset: string }, name: string) {
    const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(result.dataset));
    const signature = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join("");
    setDataset({ token: result.dataset, key: signature, name }); setFilters({ store: "", division: "", category: "" }); setDraft(null);
  }
  async function logout() {
    setAuthError("");
    const result = await supabase?.auth.signOut();
    if (result?.error) { setAuthError(result.error.message); return; }
    clearDataset(); setPanel(""); setChat(false);
  }
  const toggle = (name: typeof panel) => setPanel(panel === name ? "" : name);
  return <Appearance.Provider value={{ ...preference, reduced }}>
    <div className={"shell" + (preference.dark ? " dark" : "") + (!nav ? " collapsed" : "") + (reduced ? " reduced" : "")}
      style={{ "--accent": preference.accent } as CSSProperties}>
      <a className="skip-link" href="#workspace-main">Skip to content</a>
      <Sidebar page={page} open={nav} navigate={navigate} />
      <main id="workspace-main">
        <header>
          <button className="icon-button" aria-label="Toggle sidebar" aria-controls="workspace-menu" aria-expanded={nav} onClick={() => setNav(!nav)}><Menu size={19} /></button>
          <SearchBox base={base} options={options.data} navigate={navigate} />
          <button className="icon-button" aria-label="Notifications" aria-expanded={panel === "alerts"} onClick={() => toggle("alerts")}><Bell size={18} /></button>
          <button className="icon-button" aria-label="Appearance" aria-expanded={panel === "settings"} onClick={() => toggle("settings")}><Settings size={18} /></button>
          <button className="icon-button theme-switch" aria-label="Toggle theme" onClick={() => setPreference({ ...preference, dark: !preference.dark })}>
            {preference.dark ? <Sun size={18} /> : <Moon size={18} />}</button>
          <button className="account-button" onClick={() => toggle(user ? "account" : "login")}><LogIn size={16} />{user ? "Account" : "Connect Account"}</button>
        </header>
        {panel === "settings" && <section className="panel toolbar settings header-panel"><h2>Appearance</h2>
          <div className="button-row">{accents.map(([name, color]) => <button className="swatch" aria-label={name} aria-pressed={preference.accent === color}
            key={color} style={{ "--swatch": color } as CSSProperties} onClick={() => setPreference({ ...preference, accent: color })} />)}</div>
          <label className="field"><span>Chart bar thickness</span><input type="range" min="10" max="42" value={preference.width}
            onChange={event => setPreference({ ...preference, width: Number(event.target.value) })} /></label>
          <label className="check"><input type="checkbox" checked={preference.dark} onChange={event => setPreference({ ...preference, dark: event.target.checked })} />Dark theme</label>
          <label className="check"><input type="checkbox" checked={preference.reduced}
            onChange={event => setPreference({ ...preference, reduced: event.target.checked })} />Reduce animations</label>
        </section>}
        {panel === "alerts" && <section className="panel header-panel"><div className="section-head"><h2>Notifications</h2>
          <button onClick={() => navigate("warnings")}>Open Early Warning Center</button></div>
          {alerts.pending && <p role="status">Loading alerts…</p>}{alerts.error && <p role="alert">{alerts.error}</p>}
          <ul>{alerts.data?.rows?.map((row, index) => <li key={index}>
            <button onClick={() => navigate("warnings", row)}>{row.severity} · {row.alert_type} · {row.product_id}</button>
          </li>)}</ul>{alerts.data && !alerts.data.rows?.length && <p>No alerts in this selection.</p>}</section>}
        {panel === "account" && <section className="panel section-head header-panel"><div><h2>Account</h2><p>{user?.email}</p></div>
          <button onClick={() => void logout()}>Log out</button></section>}
        {authError && <p className="panel" role="alert">{authError}</p>}
        {panel === "login" ? <Login dismiss={() => setPanel("")} /> : <>
          <div className="workspace-heading">
            <div><p className="dataset"><span />{dataset.name}{options.data?.analysis_date && <> · {options.data.analysis_date}</>}</p><h1 key={page} className="workspace-title">{pages[page]}</h1></div>
            {page !== "upload" && <div className="global-filters" aria-label="Workspace filters">
              <Pick name="Division" value={filters.division} options={options.data?.divisions ?? []} all="All divisions"
                onChange={division => setFilters({ ...filters, division })} />
              <Pick name="Store" value={filters.store} options={options.data?.stores ?? []} all="All stores" onChange={store => setFilters({ ...filters, store })} />
              <Pick name="Category" value={filters.category} options={options.data?.categories ?? []} all="All categories"
                onChange={category => setFilters({ ...filters, category })} />
              {Object.values(filters).some(Boolean) && <button onClick={() => setFilters({ store: "", division: "", category: "" })}>Clear filters</button>}
            </div>}
          </div>
          {options.error && <p className="methodology" role="alert">{options.error} <button onClick={options.retry}>Retry filters</button></p>}
          <motion.div className="stack" data-dashboard={page} key={page + "/" + (page === "upload" ? "source-files" : dataset.key) + "/" + targetKey} initial={reduced ? false : { opacity: .65, y: page === "overview" ? 0 : 5 }}
            animate={{ opacity: 1, y: 0 }} transition={{ duration: reduced ? 0 : .22 }}>
            {page === "overview" ? <WarehouseHero reduced={reduced} onInvestigate={() => navigate("risk")} />
              : <DashboardIntro page={page} reduced={reduced} />}
            {page === "upload" ? <UploadWorkspace dataset={dataset.token} activate={(result, name) => void activate(result, name)} restore={clearDataset} />
              : page === "reports" ? <Reports base={base} actions={actionStore.actions} />
              : page === "tracker" ? <Tracker key={user?.id ?? "guest"} storage={actionStore} signedIn={Boolean(user)} draft={draft} />
              : <Modules page={page} base={base} risks={options.data?.risk ?? []} target={target} onTrack={row => { setDraft(row); navigate("tracker"); }} />}
          </motion.div>
        </>}
        <footer>Monetary amounts use source-dataset units. {dataset.token ? "Custom inventory session" : "Historical demo dataset"}</footer>
      </main>
      <button className="chat" aria-label={chat ? "Hide inventory assistant" : "Open inventory assistant"} aria-expanded={chat}
        onClick={() => setChat(!chat)}><span className="chat-icon" key={String(chat)}>{chat ? <X /> : <MessageCircle />}</span></button>
      <Copilot key={dataset.key + "/" + (user?.id ?? "guest")} open={chat} onClose={() => setChat(false)} base={base} reduced={reduced} />
    </div>
  </Appearance.Provider>;
}
