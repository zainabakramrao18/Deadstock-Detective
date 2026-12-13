import streamlit as st
import plotly.io as pio
import plotly.graph_objects as go

PALETTE = ["#315C9B","#16847B","#8574B5","#C58A35","#B94E59","#64748B"]
def apply_premium_theme():
    pio.templates["deadstock"] = go.layout.Template(layout=go.Layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", colorway=PALETTE,
        font=dict(family="Arial, sans-serif",color="#26364C",size=13),
        title=dict(x=.02,font=dict(size=17,color="#142740")),
        margin=dict(l=24,r=24,t=65,b=48), bargap=.32,
        xaxis=dict(automargin=True,gridcolor="#E8EDF4",zerolinecolor="#D1DCE8"),
        yaxis=dict(automargin=True,gridcolor="#E8EDF4",zerolinecolor="#D1DCE8"),
        hoverlabel=dict(bgcolor="#FFFFFF",font_color="#142740"),
        legend=dict(orientation="h",y=-.22)))
    pio.templates.default="deadstock"
    st.markdown("""
    <style>
    .stApp {background:#F3F6FA;color:#142740}
    .block-container {max-width:1500px;padding-top:3rem;padding-bottom:5rem}
    [data-testid="stHeader"] {background:#F3F6FA}
    [data-testid="stSidebar"] {background:#E8EEF6;border-right:1px solid #D4DFEC}
    h1,h2,h3 {color:#142740!important;letter-spacing:-.5px}
    [data-testid="stMetric"] {background:white;border:1px solid #DCE5EF;border-radius:14px;padding:18px;min-height:110px;box-shadow:0 4px 16px #1936570A;animation:ds-rise .65s ease both}
    [data-testid="stMetricValue"] {font-size:clamp(1.2rem,2vw,1.85rem);font-weight:700;color:#142740}
    [data-testid="stPlotlyChart"] {background:white;border:1px solid #DCE5EF;border-radius:14px;padding:12px;animation:ds-rise .75s ease both}
    [data-testid="stAlert"] {border-radius:12px;animation:ds-rise .6s ease both}
    [data-testid="stCaptionContainer"] p {color:#52647B!important}
    [data-testid="stDataFrame"] {border:1px solid #DCE5EF;border-radius:12px;overflow:hidden}
    [data-testid="stRadio"] [role="radiogroup"] {gap:8px;flex-wrap:wrap}
    [data-testid="stRadio"] [role="radiogroup"] label {background:#fff;border:1px solid #DCE5EF;padding:8px 12px;border-radius:8px}
    [data-testid="stRadio"] label:has(input:checked) {background:#DCE9F8;border-color:#315C9B}
    .st-key-top_navigation {background:#E8EEF6;padding:12px;border-radius:14px}
    .st-key-floating_copilot {position:fixed;bottom:22px;right:24px;width:auto;z-index:999}
    .st-key-floating_copilot button {background:#173B66;color:white;border-radius:50%;width:58px;height:58px;box-shadow:0 5px 20px #173B6650;font-size:24px}
    .ds-brand {background:linear-gradient(115deg,#142740,#244D7D);border-radius:18px;padding:32px;color:white;margin-bottom:12px;position:relative;overflow:hidden}
    .ds-brand h1 {color:white!important;font-size:clamp(2rem,4vw,3.4rem)!important;margin:0}
    .ds-brand p {color:#D9E8F8;font-size:1.25rem;margin:8px 0}
    .ds-brand:after {content:"";position:absolute;right:24px;top:20px;width:100px;height:100px;border:1px solid #ffffff40;border-radius:50%;background:conic-gradient(transparent 0 280deg,#ffffff30 360deg);animation:ds-spin 4s linear 2}
    @keyframes ds-spin {to{transform:rotate(360deg)}}
    @keyframes ds-rise {from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
    @media(max-width:700px){.ds-brand:after{display:none}.ds-brand{padding:20px}}
    @media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
    </style>
    """,unsafe_allow_html=True)

def show_command_center_banner():
    st.markdown('<section class="ds-brand"><div style="letter-spacing:2px;color:#C6DBF2;font-size:12px">INVENTORY INTELLIGENCE PLATFORM</div><h1>◈ DeadStock Detective</h1><p>AI-Powered Inventory Intelligence</p><div style="color:#D9E8F8">Detect risk · Protect working capital · Plan recovery</div></section>',unsafe_allow_html=True)

def style_chart(fig):
    fig.update_layout(template="deadstock",paper_bgcolor="#FFFFFF",plot_bgcolor="#FFFFFF",
        font=dict(color="#26364C",size=13),title=dict(x=.02),margin=dict(l=24,r=24,t=65,b=55))
    for trace in fig.data:
        if trace.type=="bar":
            trace.marker.line.width=0
            if trace.orientation=="h":
                fig.update_yaxes(automargin=True)
                fig.update_layout(height=max(360,min(850,110+36*len(trace.y))) if trace.y is not None else 400)
        elif trace.type=="pie":
            trace.update(textinfo="percent",textposition="inside",marker=dict(line=dict(color="#FFFFFF",width=2)))
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    return fig

def render_chart(fig, **kwargs):
    kwargs.pop("theme",None)
    st.plotly_chart(style_chart(fig),theme=None,**kwargs)
