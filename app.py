"""
app.py — TPRM Dashboard entrypoint / router.

This file holds no screen content. It defines a small branded header, the
top navigation menu, and a footer -- everything here is a "frame" that
surrounds whichever screen is selected. Each screen is a self-contained
file in screens/; this file's only job is routing between them.

Run with:  streamlit run app.py
"""
import streamlit as st

from common.i18n import tr, LANG_OPTIONS

st.set_page_config(page_title="TPRM Dashboard", layout="wide")

if "lang" not in st.session_state:
    st.session_state["lang"] = "EN"

header_col, lang_col = st.columns([5, 1])
with header_col:
    st.markdown(
        f"""
        <div style="background-color:#102A43; padding:18px 28px; border-radius:8px; margin-bottom:10px;">
            <div style="color:#F4F2EC; font-family:'Lora', serif; font-size:1.6rem; font-weight:700; line-height:1.2;">
                {tr("header_title")}
            </div>
            <div style="color:#9FB4C7; font-family:'Inter', sans-serif; font-size:0.85rem; margin-top:2px;">
                {tr("header_subtitle")}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with lang_col:
    st.caption(tr("lang_label"))
    st.radio("lang_picker", LANG_OPTIONS, key="lang", horizontal=True, label_visibility="collapsed")

overview = st.Page("screens/overview.py", title=tr("nav_overview"), icon=":material/dashboard:", default=True)
inventory = st.Page("screens/vendor_inventory.py", title=tr("nav_inventory"), icon=":material/list_alt:")
profile = st.Page("screens/vendor_profile.py", title=tr("nav_profile"), icon=":material/search:")
kri = st.Page("screens/kri_monitoring.py", title=tr("nav_kri"), icon=":material/show_chart:")
concentration = st.Page("screens/concentration_risk.py", title=tr("nav_concentration"), icon=":material/public:")
about = st.Page("screens/about.py", title=tr("nav_about"), icon=":material/info:")

pg = st.navigation(
    [overview, inventory, profile, kri, concentration, about],
    position="top",
)
pg.run()

st.markdown(
    f"""
    <div style="border-top:2px solid #102A43; margin-top:18px; padding:10px 28px 4px 28px;
                display:flex; justify-content:space-between; align-items:center;">
        <span style="color:#102A43; font-family:'Inter', sans-serif; font-size:0.8rem; font-weight:500;">
            {tr("footer")}
        </span>
        <span style="color:#5B6B79; font-family:'Inter', sans-serif; font-size:0.75rem;">
            {tr("footer_built_with")}
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)
