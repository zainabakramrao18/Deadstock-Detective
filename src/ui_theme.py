import streamlit as st
import plotly.io as pio
import plotly.graph_objects as go

# One place to change the colours of the whole app.
THEMES = {
    "light": dict(bg="#F3F6FA", surface="#FFFFFF", side="#E8EEF6", border="#E2DFF0",
                  text="#142740", muted="#5F5B78", primary="#5B4BDB", soft="#ECE9FD",
                  grid="#ECEAF4"),
    "dark": dict(bg="#0F172A", surface="#1E293B", side="#171522", border="#322F46",
                 text="#EEECF8", muted="#A9A5C2", primary="#7C6CF0", soft="#2B2650",
                 grid="#2D2A40"),
}
PALETTE = ["#6D5DE7", "#12A594", "#E5679A", "#E09B2D", "#3E9BD6", "#8A87A3"]


ACCENTS = {"Corporate Navy":"#315C9B","Royal Indigo":"#6355CF","Emerald Teal":"#16847B","Graphite":"#64748B","Electric Blue":"#2563EB","Amethyst":"#9333EA"}

def current_colors():
    colors = THEMES[current_mode()].copy()
    colors["primary"] = ACCENTS.get(st.session_state.get("accent_palette"), ACCENTS["Corporate Navy"])
    return colors

def current_mode():
    return "dark" if st.session_state.get("dark_mode") else "light"


def _template(c):
    axis = dict(automargin=True, gridcolor=c["grid"], zerolinecolor=c["border"])
    return go.layout.Template(layout=go.Layout(
        paper_bgcolor=c["surface"], plot_bgcolor=c["surface"], colorway=[c["primary"], *PALETTE[1:]],
        font=dict(family="Inter, Arial, sans-serif", color=c["text"], size=13),
        title=dict(x=.02, font=dict(size=16, color=c["text"])),
        margin=dict(l=24, r=24, t=64, b=48), bargap=.32, xaxis=axis, yaxis=axis,
        hoverlabel=dict(bgcolor=c["surface"], font_color=c["text"]),
        legend=dict(orientation="h", y=-.22)))


# Registered once per theme so two users in different modes never clash.
for _name, _colors in THEMES.items():
    pio.templates[f"deadstock_{_name}"] = _template(_colors)
pio.templates["deadstock"] = _template(THEMES["light"])


CSS = """
.stApp, [data-testid="stHeader"] {background:var(--bg);color:var(--text)}
[data-testid="stSidebar"] {background:var(--side);border-right:1px solid var(--border)}
.block-container {max-width:1500px;padding-top:3.5rem;padding-bottom:5rem}
:is(.stApp,[role="dialog"]) h1, :is(.stApp,[role="dialog"]) h2, :is(.stApp,[role="dialog"]) h3, :is(.stApp,[role="dialog"]) h4, :is(.stApp,[role="dialog"]) p, :is(.stApp,[role="dialog"]) li, :is(.stApp,[role="dialog"]) label,
:is(.stApp,[role="dialog"]) summary, :is(.stApp,[role="dialog"]) [data-testid="stMetricValue"], :is(.stApp,[role="dialog"]) [data-testid="stHeader"] button,
[role="dialog"] h2, [role="dialog"] p, [role="dialog"] label {color:var(--text)}
:is(.stApp,[role="dialog"]) [data-testid="stCaptionContainer"] p {color:var(--muted)}
[data-testid="stMetric"] {background:var(--surface);border:1px solid var(--border);border-left:4px solid var(--primary);border-radius:14px;padding:16px;min-height:108px}
[data-testid="stMetricValue"] {font-size:clamp(1.2rem,2vw,1.8rem);font-weight:700}
[data-testid="stPlotlyChart"] {background:var(--surface);box-shadow:0 0 0 1px var(--border);border-radius:14px;overflow:hidden}
[data-testid="stExpander"] details, [data-testid="stForm"] {border-color:var(--border);background:var(--surface);border-radius:12px}
[data-testid="stDataFrame"] {border:1px solid var(--border);border-radius:12px;overflow:hidden}
:is(.stApp,[role="dialog"]) [data-testid^="stBaseButton"]:not([data-testid="stBaseButton-primary"]):not([data-testid="stBaseButton-header"]),
[data-testid="stFileUploaderDropzone"], [data-baseweb="select"] > div, [data-baseweb="input"],
[data-baseweb="base-input"], [data-baseweb="textarea"], :is(.stApp,[role="dialog"]) input, :is(.stApp,[role="dialog"]) textarea,
[data-testid="stChatInput"] > div, [role="dialog"] {background-color:var(--surface);color:var(--text);border-color:var(--border)}
[data-baseweb="popover"] > div, [data-baseweb="menu"], [role="listbox"], [role="option"] {background:var(--surface);color:var(--text)}
[data-testid="stBaseButton-primary"], [data-baseweb="tag"] {background:var(--primary);border-color:var(--primary)}
:is(.stApp,[role="dialog"]) [data-testid="stBaseButton-primary"] p, [data-baseweb="tag"] span {color:#fff}
[data-testid="stTabs"] [aria-selected="true"] p {color:var(--primary)}
.st-key-top_navigation {background:var(--side);border:1px solid var(--border);padding:12px;border-radius:14px}
.st-key-navigation [data-testid="stRadioGroup"] {gap:8px;flex-wrap:wrap}
.st-key-navigation [data-testid="stRadioOption"] {background:var(--surface);border:1px solid var(--border);padding:8px 16px;border-radius:999px;margin:0}
.st-key-navigation [data-testid="stRadioOption"] > div > div:first-child {display:none}
.st-key-navigation [data-testid="stRadioOption"][data-selected="true"] {background:var(--primary);border-color:var(--primary)}
:is(.stApp,[role="dialog"]) .st-key-navigation [data-testid="stRadioOption"][data-selected="true"] p {color:#fff}
:is(.stApp,[role="dialog"]) button[data-variant="segmented_control"] {background:var(--surface);border-color:var(--border);color:var(--text)}
:is(.stApp,[role="dialog"]) button[data-variant="segmented_control"][aria-checked="true"] {background:var(--soft);border-color:var(--primary)}
[data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"],
[data-testid="stNumberInput"] [role="group"], [data-testid="stNumberInput"] button {background:var(--surface);color:var(--text);border-color:var(--border)}
[data-testid="stSelectbox"] input, [data-testid="stMultiSelect"] input {background:transparent!important}
[data-testid="stAlertContainer"] {background:var(--soft)}
:is(.stApp,[role="dialog"]) [data-testid="stAlertContainer"] p {color:var(--text)}
.st-key-floating_copilot {position:fixed;bottom:22px;right:24px;width:auto;z-index:999}
.st-key-floating_copilot button {background:var(--primary)!important;border-radius:50%;width:58px;height:58px;font-size:24px}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary:hover {background:var(--surface);color:var(--text)}
input::placeholder, textarea::placeholder {color:var(--muted)!important;-webkit-text-fill-color:var(--muted)!important;opacity:1}
.ds-brand {background:linear-gradient(115deg,#142740,var(--primary));border-radius:18px;padding:28px 32px;margin-bottom:8px}
:is(.stApp,[role="dialog"]) .ds-brand h1, :is(.stApp,[role="dialog"]) .ds-brand p, :is(.stApp,[role="dialog"]) .ds-brand div {color:#fff}
.ds-brand h1 {font-size:clamp(1.8rem,3.5vw,2.8rem);margin:0;padding:0}
.ds-brand p {margin:8px 0 0}
.st-key-enterprise_header {background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:12px}
.st-key-enterprise_header button {min-height:40px}
[data-testid="stMetric"], [data-testid="stPlotlyChart"], [data-testid="stAlert"] {animation:ds-enter .45s ease-out both}
[data-testid="stMetric"] {transition:box-shadow .2s,transform .2s}
[data-testid="stMetric"]:hover {transform:translateY(-2px);box-shadow:0 8px 24px #00000012}
@keyframes ds-enter {from{opacity:.25;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes ds-scan {from{transform:translateX(-120%)}to{transform:translateX(120%)}}
@keyframes ds-glow {50%{box-shadow:0 0 20px color-mix(in srgb,var(--primary) 25%,transparent)}}
.ds-brand {position:relative;overflow:hidden;isolation:isolate}
.ds-brand:after {content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(110deg,transparent 35%,#ffffff25 50%,transparent 65%);animation:ds-scan 2.8s ease-in-out 2}
[data-testid="stPlotlyChart"] .barlayer .point path {animation:ds-enter .8s ease-out both}
[data-testid="stPlotlyChart"] .pielayer .slice {animation:ds-enter .7s ease-out both}
[data-testid="stPlotlyChart"] .scatterlayer {animation:ds-enter .9s ease-out both}
[data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] {animation-delay:.12s}
[data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] {animation-delay:.24s}
[data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] {animation-delay:.36s}
.st-key-floating_copilot button {animation:ds-glow 1.8s ease-in-out 3}
.st-key-executive_brief {border:1px solid var(--border);border-radius:16px;padding:18px;background:var(--surface);animation:ds-enter .8s ease both}
.st-key-top_navigation button, [data-testid="stBaseButton-primary"] {transition:transform .18s,box-shadow .18s}
.st-key-top_navigation button:hover, [data-testid="stBaseButton-primary"]:hover {transform:translateY(-2px)}
 .st-key-side_navigation [data-testid="stVerticalBlock"] {gap:4px}
.st-key-side_navigation button {justify-content:flex-start;border:0;border-radius:8px;min-height:36px;transition:transform .2s,background .2s}
.st-key-side_navigation button:hover {transform:translateX(4px);background:var(--soft)}
.st-key-side_navigation button p {font-size:13px;text-align:left}
.st-key-side_navigation [data-testid="stBaseButton-primary"] {box-shadow:0 4px 12px #00000018}
.st-key-side_navigation [data-testid="stBaseButton-primary"]:hover {background:var(--primary)}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:1rem}
@keyframes ds-grow-up {from{transform:scaleY(0);opacity:.4}to{transform:scaleY(1);opacity:1}}
@keyframes ds-grow-right {from{transform:scaleX(0);opacity:.4}to{transform:scaleX(1);opacity:1}}
@keyframes ds-reveal {from{opacity:0}to{opacity:1}}
[data-testid="stPlotlyChart"] .barlayer .point path {transform-box:fill-box;transform-origin:center bottom;animation:ds-grow-up .85s cubic-bezier(.2,.7,.2,1) both}
[data-testid="stPlotlyChart"] .barlayer .trace.bars .point:nth-child(2) path {animation-delay:.09s}
[data-testid="stPlotlyChart"] .barlayer .trace.bars .point:nth-child(3) path {animation-delay:.18s}
[data-testid="stPlotlyChart"] .indicatorlayer {animation:ds-reveal 1.1s ease both}
[data-testid="stPlotlyChart"] .scatterlayer .js-line {animation:ds-reveal 1.2s ease both}
[data-testid="stPlotlyChart"] .pielayer {animation:ds-reveal 1s ease both}
[data-testid="stPlotlyChart"]:hover {box-shadow:0 6px 24px #00000012;transition:box-shadow .25s}
 
.st-key-side_navigation button {display:flex!important;justify-content:flex-start!important;text-align:left!important;padding-left:12px!important}
.st-key-side_navigation button > div {width:100%;justify-content:flex-start!important;text-align:left!important}
.st-key-side_navigation button [data-testid="stMarkdownContainer"], .st-key-side_navigation button p {width:100%;text-align:left!important;margin-left:0!important}
.st-key-side_navigation [data-testid="stCaptionContainer"] {text-align:left!important}

@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
@media(max-width:700px){.ds-brand{padding:20px}}
"""

# Tables are drawn on a canvas that CSS colours cannot reach, so invert them.
DARK_CSS = """
[data-testid="stDataFrame"] canvas, [data-testid="stJson"] {filter:invert(.91) hue-rotate(180deg)}
"""


def apply_premium_theme():
    mode = current_mode()
    colors = current_colors()
    variables = ":root{" + "".join(f"--{k}:{v};" for k, v in colors.items()) + "}"
    extra = DARK_CSS if mode == "dark" else ""
    if not st.session_state.get("motion_enabled", True):
        extra += "*,*::before,*::after{animation:none!important;transition:none!important;}"
    st.markdown(f"<style>{variables}{CSS}{extra}</style>", unsafe_allow_html=True)


def show_command_center_banner():
    st.markdown('<section class="ds-brand"><h1>◈ DeadStock Detective</h1><p>AI-Powered Inventory Intelligence &amp; Financial Recovery</p><p>Detect risk · Protect working capital · Plan recovery</p></section>', unsafe_allow_html=True)


def style_chart(fig):
    colors = current_colors()
    fig.update_layout(template=f"deadstock_{current_mode()}",
        paper_bgcolor=colors["surface"], plot_bgcolor=colors["surface"],
        colorway=[colors["primary"], *PALETTE[1:]], font=dict(color=colors["text"], size=13), title=dict(x=.02), margin=dict(l=24, r=24, t=64, b=64))
    gap = {"Slim": .65, "Balanced": .42, "Wide": .20}.get(st.session_state.get("bar_density"), .42)
    fig.update_layout(bargap=gap, bargroupgap=.15, hovermode="closest")
    if hasattr(fig.layout, "barcornerradius"):
        fig.update_layout(barcornerradius=6)
    for trace in fig.data:
        if trace.type in ("bar", "scatter", "histogram"):
            if isinstance(trace.marker.color, str) and trace.marker.color.lower() in ("#6d5de7", "#315c9b", "#5b4bdb"):
                trace.marker.color = colors["primary"]
            if trace.type == "scatter" and isinstance(trace.line.color, str) and trace.line.color.lower() in ("#6d5de7", "#315c9b", "#5b4bdb"):
                trace.line.color = colors["primary"]
        if trace.type == "bar":
            trace.marker.line.width = 0
            semantic = {"#12a594", "#e09b2d", "#e8743b", "#d9486e", "#94a3b8", "#b94e59", "#c47735", "#c58a35", "#16847b"}
            if len(fig.data) == 1 and (trace.marker.color is None or isinstance(trace.marker.color, str) and trace.marker.color.lower() not in semantic):
                trace.marker.color = colors["primary"]
            if trace.width is None:
                axis_values = trace.y if trace.orientation == "h" else trace.x
                if axis_values is not None and len(fig.data) == 1 and all(isinstance(v, str) for v in axis_values):
                    trace.width = 1-gap
            if trace.orientation == "h":
                fig.update_layout(height=max(360, min(850, 110 + 36 * len(trace.y))) if trace.y is not None else 400)
        elif trace.type == "pie":
            trace.update(textinfo="percent", textposition="inside", marker=dict(line=dict(color=colors["surface"], width=2)))
    fig.update_xaxes(automargin=True, gridcolor=colors["grid"])
    fig.update_yaxes(automargin=True, gridcolor=colors["grid"])
    return fig


def render_chart(fig, **kwargs):
    kwargs.pop("theme", None)
    st.plotly_chart(style_chart(fig), theme=None, **kwargs)
