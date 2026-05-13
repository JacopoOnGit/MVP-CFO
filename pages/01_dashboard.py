"""Dashboard — KPI overview with EBITDA, margins, Budget vs Actual, and charts."""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta

from sqlalchemy.orm import selectinload

from database.connection import get_session
from database.models import Budget, Commessa, CostoFisso, CommessaMacchinario, CommessaManodopera
from services.ebitda import ebitda_aziendale, ebitda_commessa, margine_contribuzione_commessa
from style import inject_css

MESI = ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
        "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"]


# ═══════════════════════════════════════════════════════════════════════════════
# Cached data layer — DB queries wrapped with @st.cache_data
# Returns only serializable types (dict, list, int, float, str)
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300, show_spinner=False)
def _cached_dashboard_data(anno: int, mese_num: int) -> dict:
    """Cache all dashboard queries for 5 minutes. Invalidation on anno/mese change."""
    data_inizio = date(anno, mese_num, 1)
    if mese_num == 12:
        data_fine = date(anno, 12, 31)
    else:
        data_fine = date(anno, mese_num + 1, 1) - timedelta(days=1)

    with get_session() as s:
        # EBITDA
        ebitda_data = ebitda_aziendale(s, data_inizio, data_fine)

        # Budget
        budget_rows = (
            s.query(Budget)
            .filter(Budget.anno == anno, Budget.mese == mese_num)
            .all()
        )
        budget_by_cat = {}
        for b in budget_rows:
            budget_by_cat[b.categoria] = budget_by_cat.get(b.categoria, 0.0) + b.importo_budget

        # All commesse with eager loading — extract serializable fields
        all_commesse = (
            s.query(Commessa)
            .options(
                selectinload(Commessa.cliente),
                selectinload(Commessa.righe),
                selectinload(Commessa.macchinari).selectinload(CommessaMacchinario.macchinario),
                selectinload(Commessa.manodopera).selectinload(CommessaManodopera.risorsa),
            )
            .order_by(Commessa.data_creazione.desc())
            .all()
        )

        # Commessa summary (serializable)
        commesse_summary = []
        for c in all_commesse:
            commesse_summary.append({
                "codice": c.codice,
                "cliente": c.cliente.nome if c.cliente else "—",
                "descrizione": (c.descrizione or "")[:60],
                "stato": c.stato,
                "ricavo_effettivo": c.ricavo_effettivo or 0.0,
                "data_consegna_prevista": c.data_consegna_prevista,
                "data_creazione": c.data_creazione,
                # Pass raw objects for ebitda/margine computation (not cached separately)
                "_righe": [{"tipo_riga": r.tipo_riga, "costo_totale": r.costo_totale or 0.0}
                           for r in (c.righe or [])],
                "_macchinari": [{"ore_stimate": cm.ore_stimate or 0.0, "ore_effettive": cm.ore_effettive or 0.0,
                                 "potenza_kw": cm.macchinario.potenza_kw if cm.macchinario else 10.0}
                                for cm in (c.macchinari or [])],
                "_manodopera": [{"ore_stimate": mo.ore_stimate or 0.0, "ore_effettive": mo.ore_effettive or 0.0,
                                 "costo_orario": mo.risorsa.costo_orario_azienda if mo.risorsa else 25.0}
                                for mo in (c.manodopera or [])],
            })

        # Costi fissi
        costi_fissi = s.query(CostoFisso).all()
        cf_list = [{"descrizione": cf.descrizione, "categoria": cf.categoria,
                    "importo_mensile": cf.importo_mensile, "recurring": cf.recurring}
                   for cf in costi_fissi]

    # Compute contribution margins from serialized data
    mc_values = []
    for c in commesse_summary:
        if c["ricavo_effettivo"] > 0:
            cv = sum(r["costo_totale"] for r in c["_righe"] if r["tipo_riga"] == "materiale")
            cv += sum(r["costo_totale"] for r in c["_righe"] if r["tipo_riga"] == "lavorazione_esterna")
            cv += sum(mo["costo_orario"] * (mo["ore_effettive"] or mo["ore_stimate"])
                      for mo in c["_manodopera"])
            for cm in c["_macchinari"]:
                ore = cm["ore_effettive"] or cm["ore_stimate"]
                cv += ore * cm["potenza_kw"] * 0.25  # ENERGY_COST_PER_KWH
            mc = round(c["ricavo_effettivo"] - round(cv, 2), 2)
            mc_pct = round((mc / c["ricavo_effettivo"] * 100), 2) if c["ricavo_effettivo"] else 0.0
            mc_values.append(mc)

    mc_medio = sum(mc_values) / len(mc_values) if mc_values else 0.0
    num_attive = sum(1 for c in commesse_summary if c["stato"] == "In lavorazione")
    commesse_con_ricavo_count = len([c for c in commesse_summary if c["ricavo_effettivo"] > 0])

    return {
        "ebitda": ebitda_data["ebitda"],
        "ebitda_margin_pct": ebitda_data["ebitda_margin_pct"],
        "ricavi_totali": ebitda_data["ricavi_totali"],
        "numero_commesse_periodo": ebitda_data["numero_commesse"],
        "budget_by_cat": budget_by_cat,
        "commesse_summary": commesse_summary,
        "costi_fissi": cf_list,
        "mc_medio": mc_medio,
        "num_attive": num_attive,
        "commesse_con_ricavo_count": commesse_con_ricavo_count,
    }


def main():
    inject_css()

    # ── Selectors (not cached — need to respond to user input) ──
    col_period, col_year = st.columns([2, 1])
    with col_period:
        mese = st.selectbox("Mese", MESI, index=date.today().month - 1, key="dashboard_mese")
    with col_year:
        anno = st.selectbox("Anno", list(range(date.today().year - 1, date.today().year + 3)),
                            index=1, key="dashboard_anno")

    mese_num = next(i + 1 for i, m in enumerate(MESI) if m == mese)

    # ── Load cached data ──
    data = _cached_dashboard_data(anno, mese_num)

    # ── Budget computation (fast, from cached data) ──
    budget_by_cat = data["budget_by_cat"]
    budget_ricavi = budget_by_cat.get("ricavi", 0.0)
    budget_costi_fissi = budget_by_cat.get("costi_fissi", 0.0)
    budget_costi_diretti = sum(budget_by_cat.get(c, 0.0) for c in
                               ["materiali", "lavorazioni_esterne", "macchinari", "manodopera"])
    budget_ebitda = budget_ricavi - budget_costi_diretti - budget_costi_fissi
    has_budget = len(budget_by_cat) > 0

    # ── KPI Row ──
    st.subheader(f"📊 KPI — {mese} {anno}")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if has_budget:
            delta_ebitda = data["ebitda"] - budget_ebitda
            delta_pct = round((delta_ebitda / budget_ebitda * 100), 1) if budget_ebitda else 0
            st.metric("EBITDA del periodo", f"€ {data['ebitda']:,.0f}",
                      f"vs Budget: € {delta_ebitda:+,.0f} ({delta_pct:+.1f}%)")
        else:
            st.metric("EBITDA del periodo", f"€ {data['ebitda']:,.0f}",
                      f"{data['ebitda_margin_pct']:.1f}% margin")
    with col2:
        if has_budget and budget_ricavi > 0:
            delta_ricavi = data["ricavi_totali"] - budget_ricavi
            delta_pct = round((delta_ricavi / budget_ricavi * 100), 1)
            st.metric("Ricavi totali", f"€ {data['ricavi_totali']:,.0f}",
                      f"Budget: € {budget_ricavi:,.0f} | {delta_pct:+.1f}%")
        else:
            st.metric("Ricavi totali", f"€ {data['ricavi_totali']:,.0f}",
                      f"{data['numero_commesse_periodo']} commesse")
    with col3:
        st.metric("Margine contribuzione medio", f"€ {data['mc_medio']:,.0f}")
    with col4:
        st.metric("Commesse in lavorazione", data["num_attive"])

    # ── Budget vs Actual quick summary ──
    if has_budget:
        st.markdown("---")
        st.subheader("🎯 Budget vs Actual")
        cols_bva = st.columns(5)
        cf_actual = sum(cf["importo_mensile"] for cf in data["costi_fissi"] if cf["recurring"])
        with cols_bva[0]:
            pct = round((data["ricavi_totali"] / budget_ricavi * 100), 1) if budget_ricavi else 0
            colore = "🟢" if pct >= 95 else "🟡" if pct >= 85 else "🔴"
            st.metric(f"{colore} Ricavi", f"{pct}%", "del budget")
        with cols_bva[1]:
            pct = round((cf_actual / budget_costi_fissi * 100), 1) if budget_costi_fissi else 0
            colore = "🟢" if pct <= 105 else "🟡" if pct <= 115 else "🔴"
            st.metric(f"{colore} Costi fissi", f"{pct}%", "del budget")
        with cols_bva[2]:
            pct = round((data["ebitda"] / budget_ebitda * 100), 1) if budget_ebitda else 0
            colore = "🟢" if pct >= 95 else "🟡" if pct >= 85 else "🔴"
            st.metric(f"{colore} EBITDA", f"{pct}%", "del budget")
        with cols_bva[3]:
            st.metric("Margine contribuzione", f"€ {data['mc_medio']:,.0f}", "per commessa")
        with cols_bva[4]:
            st.metric("Commesse completate", f"{data['numero_commesse_periodo']}", "nel mese")

    st.markdown("---")

    # ── Charts ──
    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("EBITDA per commessa")
        # Compute EBITDA from cached data
        ebitda_rows = []
        for c in data["commesse_summary"]:
            if c["ricavo_effettivo"] > 0:
                cv = sum(r["costo_totale"] for r in c["_righe"] if r["tipo_riga"] == "materiale")
                cv += sum(r["costo_totale"] for r in c["_righe"] if r["tipo_riga"] == "lavorazione_esterna")
                cv += sum(mo["costo_orario"] * (mo["ore_effettive"] or mo["ore_stimate"]) for mo in c["_manodopera"])
                for cm in c["_macchinari"]:
                    cv += (cm["ore_effettive"] or cm["ore_stimate"]) * cm["potenza_kw"] * 0.25
                ebitda_rows.append({
                    "Commessa": c["codice"],
                    "EBITDA (€)": round(c["ricavo_effettivo"] - round(cv, 2), 2),
                    "Ricavo (€)": c["ricavo_effettivo"],
                })

        if ebitda_rows:
            df_ebitda = pd.DataFrame(ebitda_rows[:10])
            fig = px.bar(df_ebitda, x="Commessa", y="EBITDA (€)",
                         title="EBITDA per commessa", color="EBITDA (€)",
                         color_continuous_scale=["red", "lightgray", "green"])
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Nessuna commessa con ricavi registrata.")

    with col_right:
        st.subheader("Struttura costi fissi mensili")
        cf_recurring = [cf for cf in data["costi_fissi"] if cf["recurring"]]
        if cf_recurring:
            df_cf = pd.DataFrame(cf_recurring)
            df_cf_grouped = df_cf.groupby("categoria")["importo_mensile"].sum().reset_index()
            fig = px.pie(df_cf_grouped, values="importo_mensile", names="categoria",
                         title="Composizione costi fissi mensili", hole=0.4)
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Nessun costo fisso registrato.")

    # ── Recent commesse table ──
    st.markdown("---")
    st.subheader("Riepilogo commesse recenti")
    if data["commesse_summary"]:
        rows = [{
            "Codice": c["codice"],
            "Cliente": c["cliente"],
            "Descrizione": c["descrizione"],
            "Stato": c["stato"],
            "Ricavo (€)": f"€ {c['ricavo_effettivo']:,.2f}" if c["ricavo_effettivo"] else "—",
            "Consegna": c["data_consegna_prevista"].strftime("%d/%m/%Y") if c["data_consegna_prevista"] else "—",
        } for c in data["commesse_summary"][:15]]
        st.dataframe(
            pd.DataFrame(rows), width="stretch",
            column_config={
                "Ricavo (€)": st.column_config.TextColumn(),
                "Consegna": st.column_config.TextColumn(),
            },
        )


if __name__ == "__main__":
    main()
