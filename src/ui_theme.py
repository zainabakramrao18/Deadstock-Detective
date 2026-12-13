
import streamlit as st


def apply_premium_theme():

    st.markdown("""
    <style>

    /* ========================================
       GLOBAL DESIGN SYSTEM
    ======================================== */

    :root {
        --ds-background: #0B1120;
        --ds-surface: #111B2D;
        --ds-card: #162033;
        --ds-border: #263449;
        --ds-primary: #14B8A6;
        --ds-text: #E2E8F0;
        --ds-muted: #94A3B8;
    }

    .stApp {
        background: #0B1120;
    }

    .block-container {
        max-width: 1600px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1 {
        font-size: 2.2rem !important;
        font-weight: 750 !important;
        letter-spacing: -1.2px;
        color: #F8FAFC;
    }

    h2 {
        font-weight: 650 !important;
        letter-spacing: -0.5px;
    }

    h3 {
        font-weight: 600 !important;
    }

    /* ========================================
       SIDEBAR
    ======================================== */

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #111B2D 0%,
            #0F172A 100%
        );

        border-right: 1px solid #263449;
    }

    [data-testid="stSidebar"] h1 {
        font-size: 1.35rem !important;
        letter-spacing: -0.5px;
        color: #F8FAFC;
    }

    [data-testid="stSidebar"]
    [role="radiogroup"] {
        gap: 4px;
    }

    [data-testid="stSidebar"]
    [role="radiogroup"] label {

        padding: 8px 10px;
        border-radius: 8px;
        transition: background 0.15s ease;
    }

    [data-testid="stSidebar"]
    [role="radiogroup"] label:hover {

        background: #1E293B;
    }

    [data-testid="stSidebar"]
    [role="radiogroup"]
    label:has(input:checked) {

        background: rgba(20, 184, 166, 0.13);
        border-left: 3px solid #14B8A6;
    }

    /* ========================================
       KPI CARDS
    ======================================== */

    [data-testid="stMetric"] {

        background: linear-gradient(
            145deg,
            #172338,
            #111B2D
        ) !important;

        border: 1px solid #263449 !important;
        border-radius: 16px !important;

        padding: 20px !important;

        min-height: 115px;

        box-shadow:
            0 4px 16px rgba(0, 0, 0, 0.12);

        transition:
            border-color 0.2s ease,
            transform 0.2s ease;
    }

    [data-testid="stMetric"]:hover {

        border-color: #14B8A6 !important;
        transform: translateY(-2px);
    }

    [data-testid="stMetricLabel"] {

        color: #94A3B8 !important;
        font-weight: 500;
    }

    [data-testid="stMetricValue"] {

        font-size: clamp(
            1.3rem,
            2.1vw,
            1.85rem
        ) !important;

        font-weight: 700;
        letter-spacing: -0.7px;
        color: #F8FAFC;
    }

    /* ========================================
       BUTTONS
    ======================================== */

    .stButton > button,
    .stDownloadButton > button {

        border-radius: 10px;
        font-weight: 600;
        min-height: 42px;
        transition: all 0.15s ease;
    }

    button[kind="primary"] {

        background: #0D9488;
        border: 1px solid #14B8A6;
        color: #FFFFFF;
    }

    button[kind="primary"]:hover {

        background: #0F766E;
        border-color: #2DD4BF;
    }

    /* ========================================
       TABS
    ======================================== */

    [data-baseweb="tab-list"] {

        gap: 8px;
        padding: 6px;
        background: #111B2D;
        border-radius: 12px;
        border: 1px solid #263449;
        flex-wrap: wrap;
    }

    [data-baseweb="tab"] {

        border-radius: 8px;
        padding: 10px 14px;
        font-weight: 550;
    }

    [data-baseweb="tab"][aria-selected="true"] {

        background: rgba(20, 184, 166, 0.12);
        color: #5EEAD4;
    }

    /* ========================================
       TABLES AND CHARTS
    ======================================== */

    [data-testid="stDataFrame"] {

        border: 1px solid #263449;
        border-radius: 12px;
        overflow: hidden;
    }

    [data-testid="stPlotlyChart"] {

        background: #111B2D;
        border: 1px solid #263449;
        border-radius: 14px;
        padding: 8px;
    }

    /* ========================================
       FORMS AND INPUTS
    ======================================== */

    [data-testid="stForm"] {

        background: #111B2D;
        border: 1px solid #263449;
        border-radius: 14px;
        padding: 20px;
    }

    [data-baseweb="input"],
    [data-baseweb="select"] {

        border-radius: 9px;
    }

    [data-testid="stFileUploader"] {

        border-radius: 12px;
    }

    [data-testid="stExpander"] {

        border: 1px solid #263449;
        border-radius: 12px;
    }

    /* ========================================
       AI COPILOT
    ======================================== */

    [data-testid="stChatMessage"] {

        background: #111B2D;
        border: 1px solid #263449;
        border-radius: 14px;
        padding: 12px;
        margin-bottom: 8px;
    }

    /* ========================================
       GENERAL DETAILS
    ======================================== */

    hr {
        border-color: #263449 !important;
    }

    [data-testid="stCaptionContainer"] {

        color: #94A3B8;
    }

    [data-testid="stAlert"] {

        border-radius: 10px;
    }

    ::-webkit-scrollbar {
        width: 7px;
        height: 7px;
    }

    ::-webkit-scrollbar-thumb {
        background: #334155;
        border-radius: 10px;
    }

    @media (max-width: 768px) {

        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }

        h1 {
            font-size: 1.65rem !important;
        }

        [data-testid="stMetric"] {
            padding: 14px !important;
        }
    }

    @media (prefers-reduced-motion: reduce) {

        * {
            transition: none !important;
        }

        [data-testid="stMetric"]:hover {
            transform: none;
        }
    }

    </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    <style>
    @keyframes ds-enter { from { opacity: .5; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }
    .stApp { background: radial-gradient(ellipse at 85% 0%, #182644 0%, transparent 45%), #0B1120; }
    [data-testid="stMetric"], [data-testid="stPlotlyChart"] { animation: ds-enter .35s ease-out both; box-shadow: 0 8px 28px #0003; }
    [data-testid="stMetric"] { border-top: 2px solid #2DD4BF !important; }
    [data-testid="stMetricValue"] { font-variant-numeric: tabular-nums; }
    [data-testid="stCaptionContainer"] p { color: #A8B8CF !important; }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
    </style>
    """, unsafe_allow_html=True)

    import plotly.io as pio
    import plotly.graph_objects as go
    pio.templates["deadstock"] = go.layout.Template(
        layout=go.Layout(
            paper_bgcolor="#111B2D", plot_bgcolor="#111B2D",
            font=dict(family="Arial, sans-serif", color="#DCE7F5", size=13),
            title=dict(font=dict(size=17, color="#F8FAFC"), x=0.03),
            colorway=["#2DD4BF", "#818CF8", "#38BDF8", "#FBBF24", "#FB7185", "#A78BFA"],
            hoverlabel=dict(bgcolor="#1E293B", font_color="#F8FAFC"),
            xaxis=dict(gridcolor="#263449", zerolinecolor="#475569", automargin=True),
            yaxis=dict(gridcolor="#263449", zerolinecolor="#475569", automargin=True),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=24,r=24,t=60,b=32), bargap=0.24
        ),
        data=dict(bar=[go.Bar(marker=dict(line=dict(width=0)))],
                  scatter=[go.Scatter(line=dict(width=3), marker=dict(size=7))],
                  pie=[go.Pie(marker=dict(line=dict(color="#111B2D",width=2)))])
    )
    pio.templates.default = "deadstock"
    st.markdown("""
    <style>
    [data-testid="stPlotlyChart"] { padding: 12px; transition: border-color .2s; }
    [data-testid="stPlotlyChart"]:hover { border-color: #64748B; }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #23334C; }
    .stButton > button:hover, .stDownloadButton > button:hover { box-shadow: 0 0 16px #14B8A633; }
    :focus-visible { outline: 2px solid #5EEAD4 !important; outline-offset: 2px; }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    <style>
    @keyframes ds-orbit { to { transform: rotate(360deg); } }
    @keyframes ds-sweep { 0% { transform: translateX(-110%); } 100% { transform: translateX(110%); } }
    @keyframes ds-pulse { 50% { opacity: .35; box-shadow: 0 0 22px #5eead4; } }
    @keyframes ds-reveal { from { opacity: 0; transform: translateY(24px) scale(.98); } to { opacity: 1; transform: none; } }
    .ds-hero { position:relative; overflow:hidden; isolation:isolate; border:1px solid #5264a3; border-radius:24px; padding:32px; margin-bottom:18px; background:linear-gradient(115deg,#101a36,#24305d 55%,#124b53); min-height:180px; }
    .ds-hero:before { content:""; position:absolute; z-index:-1; inset:0; background:linear-gradient(110deg,transparent 30%,#8cecff22 50%,transparent 70%); animation:ds-sweep 5s ease-in-out 2; }
    .ds-hero h1 { margin:8px 0; font-size:clamp(1.8rem,4vw,3rem)!important; }
    .ds-hero p { color:#d0dff8; max-width:65%; }
    .ds-orbit { position:absolute; right:7%; top:18px; width:142px; height:142px; border-radius:50%; border:1px solid #5eead477; background:repeating-radial-gradient(circle,#5eead422 0 1px,transparent 2px 23px); }
    .ds-orbit:after { content:""; position:absolute; inset:0; border-radius:50%; background:conic-gradient(from 0deg,transparent 0 280deg,#5eead477 360deg); animation:ds-orbit 4s linear 3; }
    .ds-live { display:inline-block; width:9px; height:9px; background:#5eead4; border-radius:50%; margin-right:8px; animation:ds-pulse 1.5s ease-in-out 5; }
    [data-testid="stMetric"] { animation:ds-reveal .85s cubic-bezier(.2,.8,.2,1) both; background:linear-gradient(145deg,#26375a,#111b2d)!important; border-radius:20px!important; }
    [data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] { animation-delay:.12s; }
    [data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] { animation-delay:.24s; }
    [data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] { animation-delay:.36s; }
    [data-testid="stPlotlyChart"] { animation:ds-reveal .9s ease-out both; }
    @media(max-width:700px){ .ds-orbit{display:none;} .ds-hero p{max-width:100%;} .ds-hero{padding:20px;} }
    @media(prefers-reduced-motion:reduce){ *,*::before,*::after{animation:none!important;transition:none!important;} }
    </style>
    """, unsafe_allow_html=True)

def show_command_center_banner():
    st.markdown("""
    <section class="ds-hero">
      <div class="ds-orbit" aria-hidden="true"></div>
      <div style="color:#99f6e4;font-size:12px;letter-spacing:2px;font-weight:700"><span class="ds-live"></span>DEADSTOCK DETECTIVE / 2.1</div>
      <h1>Inventory Command Center</h1>
      <p>Detect hidden exposure. Explore recovery strategies. Turn inventory intelligence into action.</p>
    </section>
    """, unsafe_allow_html=True)
