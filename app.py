"""MVP CFO — Virtual CFO Assistant for Italian CNC Manufacturing SMEs."""

import os
import streamlit as st

from database.connection import SessionLocal
from database.seed import seed_database
from style import inject_css

# Simple password protection — set MVP_CFO_PASSWORD in .env to enable
APP_PASSWORD = os.getenv("MVP_CFO_PASSWORD", "")


def main():
    st.set_page_config(
        page_title="MVP CFO — Assistente Finanziario",
        page_icon="🏭",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_css()

    # Password gate (only if configured)
    if APP_PASSWORD:
        if "authenticated" not in st.session_state:
            st.session_state.authenticated = False

        if not st.session_state.authenticated:
            st.markdown("""
            <div style="text-align:center; padding:3rem 1rem;">
                <div style="font-size:3rem;">🏭</div>
                <h2>MVP CFO</h2>
                <p>Assistente Finanziario — Accesso Protetto</p>
            </div>
            """, unsafe_allow_html=True)
            pwd = st.text_input("Password", type="password", key="auth_pwd")
            if st.button("Accedi"):
                if pwd == APP_PASSWORD:
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.error("Password errata.")
            return

    # Initialize database and seed demo data if empty
    with SessionLocal() as session:
        seed_database(session)

    # Redirect to dashboard — no pointless landing page
    st.switch_page("pages/01_dashboard.py")


if __name__ == "__main__":
    main()
