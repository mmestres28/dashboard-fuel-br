"""Shared executive CSS injected on every page."""
import streamlit as st


def inject_css():
    st.markdown("""
<style>
html, body, [class*="css"] { font-family: 'Arial','Helvetica',sans-serif; }

[data-testid="metric-container"] {
    background: linear-gradient(135deg,#111F36 0%,#0D1829 100%);
    border-radius:6px; padding:14px 16px 12px 16px;
    border:1px solid rgba(46,134,171,.18);
    border-top:3px solid #2E86AB; min-height:80px;
}
[data-testid="stMetricValue"] {
    font-size:1.2rem!important; font-weight:700!important;
    color:#E8EDF4!important; line-height:1.2!important;
}
[data-testid="stMetricLabel"] {
    font-size:.68rem!important; color:#6B90B8!important;
    text-transform:uppercase; letter-spacing:.7px; font-weight:500!important;
}
h2 {
    font-size:1.0rem!important; font-weight:600!important;
    color:#C8D8E8!important; border-bottom:1px solid #1A2D47;
    padding-bottom:5px; letter-spacing:.2px;
}
h3 { font-size:.9rem!important; font-weight:500!important; color:#8FA8C8!important; }
hr { border:none!important; border-top:1px solid #1A2D47!important; margin:.8rem 0!important; }
[data-testid="stSidebar"] { background:#091422!important; border-right:1px solid #1A2D47; }
[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 { border-bottom:none!important; }
[data-testid="stDataFrame"] { border-radius:5px; border:1px solid #1A2D47; }
[data-testid="stInfo"] {
    background:rgba(46,134,171,.1)!important;
    border-left:3px solid #2E86AB!important; border-radius:4px; font-size:.83rem;
}
[data-testid="stCaptionContainer"] p { font-size:.72rem!important; color:#4A6280!important; }
details summary { font-size:.85rem; color:#6B90B8; }
::-webkit-scrollbar{width:5px;height:5px}
::-webkit-scrollbar-track{background:#0C1829}
::-webkit-scrollbar-thumb{background:#2A3E5A;border-radius:3px}
</style>
""", unsafe_allow_html=True)


def page_header(title: str, subtitle: str = ""):
    st.markdown(f"""
<div style="border-bottom:1px solid #1A2D47; padding-bottom:10px; margin-bottom:18px;">
  <h1 style="font-size:1.4rem;font-weight:700;color:#E8EDF4;margin:0 0 2px 0;
             letter-spacing:-.2px;">{title}</h1>
  {'<p style="font-size:.8rem;color:#6B90B8;margin:0;letter-spacing:.3px;text-transform:uppercase">'
   + subtitle + '</p>' if subtitle else ''}
</div>
""", unsafe_allow_html=True)
