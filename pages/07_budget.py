"""Budget Annuale — pianificazione finanziaria e confronto Budget vs Actual."""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

from database.connection import get_session
from database.models import Budget, CostoFisso
from services.budget import (
    crea_budget_da_storico, budget_vs_actual_mensile, conto_economico_previsionale,
)
from style import inject_css

MESI = ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
        "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"]

CATEGORIE_BUDGET = ["ricavi", "materiali", "lavorazioni_esterne", "macchinari", "manodopera", "costi_fissi"]


@st.cache_data(ttl=600, show_spinner=False)
def _cached_budget_rows(anno: int) -> list[dict]:
    with get_session() as s:
        return [{"id": b.id, "anno": b.anno, "mese": b.mese, "voce": b.voce,
                 "categoria": b.categoria, "importo_budget": b.importo_budget}
                for b in s.query(Budget).filter(Budget.anno == anno, Budget.mese.isnot(None))
                .order_by(Budget.mese, Budget.categoria, Budget.voce).all()]


@st.cache_data(ttl=600, show_spinner=False)
def _cached_conto_economico(anno: int) -> dict:
    with get_session() as s:
        return conto_economico_previsionale(s, anno)
CATEGORIE_LABEL = {
    "ricavi": "Ricavi",
    "materiali": "Materiali",
    "lavorazioni_esterne": "Lav. esterne",
    "macchinari": "Macchinari",
    "manodopera": "Manodopera",
    "costi_fissi": "Costi fissi",
}


def main():
    inject_css()
    st.markdown("<h1 style='margin-top:0;'>📈 Budget Annuale</h1>", unsafe_allow_html=True)
    st.caption("Pianifica il fatturato, i costi e l'EBITDA atteso. Confronta ogni mese col consuntivo.")

    oggi = date.today()
    anno_corrente = oggi.year

    # --- Year selector ---
    col1, col2 = st.columns([1, 4])
    with col1:
        anno = st.selectbox("Anno", list(range(anno_corrente - 1, anno_corrente + 3)),
                            index=1)
    with col2:
        with get_session() as s:
            has_budget = s.query(Budget).filter(Budget.anno == anno).count() > 0
        if not has_budget:
            st.info(f"Nessun budget per il {anno}. Clicca 'Genera da storico' per crearlo automaticamente.")

    st.markdown("---")

    # --- Generate / Clear ---
    col_gen, col_clear, _ = st.columns([2, 2, 6])
    with col_gen:
        if st.button("📊 Crea budget da dati reali", use_container_width=True,
                     help="Genera automaticamente il budget annuale basandoti sui costi fissi attuali e sulla media dei ricavi degli ultimi 2 anni"):
            with get_session() as s:
                crea_budget_da_storico(s, anno)
            _cached_budget_rows.clear()
            _cached_conto_economico.clear()
            st.success(f"Budget {anno} generato dai dati storici.")
            st.rerun()
    with col_clear:
        if has_budget:
            if st.button("🗑️ Azzera budget", use_container_width=True):
                with get_session() as s:
                    s.query(Budget).filter(Budget.anno == anno).delete()
                    s.commit()
                _cached_budget_rows.clear()
                _cached_conto_economico.clear()
                st.success(f"Budget {anno} azzerato.")
                st.rerun()

    st.markdown("---")

    # Load budget and compute P&L from cache
    budget_rows_dicts = _cached_budget_rows(anno)
    ce = _cached_conto_economico(anno) if budget_rows_dicts else {"warning": "Nessun budget"}

    if not budget_rows_dicts:
        st.info("Nessun budget definito. Genera il budget dai dati storici o inserisci le voci manualmente qui sotto.")
        with st.expander("➕ Aggiungi voce manualmente"):
            _form_nuova_voce(anno)
        return

    # --- Conto Economico Previsionale ---
    if "warning" not in ce:
        st.subheader(f"📊 Conto Economico Previsionale {anno}")
        with st.container(border=True):
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("Ricavi", f"€ {ce['ricavi']:,.0f}")
            with col2:
                st.metric("Costi diretti", f"€ {ce['costi_diretti']:,.0f}")
            with col3:
                st.metric("Costi fissi", f"€ {ce['costi_fissi']:,.0f}")
            with col4:
                st.metric("Costo pieno", f"€ {ce['costo_pieno']:,.0f}")
            with col5:
                st.metric("EBITDA", f"€ {ce['ebitda']:,.0f}",
                         f"{ce['ebitda_margin']}% margin")

    st.markdown("---")

    # --- Tabs: monthly table & manual edit ---
    tab1, tab2, tab3 = st.tabs(["📅 Dettaglio mensile", "✏️ Modifica voci", "📊 Budget vs Actual"])

    with tab1:
        _tab_dettaglio_mensile(budget_rows_dicts, anno)

    with tab2:
        _tab_modifica_voci(budget_rows_dicts, anno)

    with tab3:
        _tab_budget_vs_actual(anno)


def _tab_dettaglio_mensile(budget_rows_dicts, anno):
    """Display budget as a pivot table: months as columns, categories as rows."""
    if not budget_rows_dicts:
        st.info("Nessuna voce di budget.")
        return

    # Build pivot
    pivot = {}
    for b in budget_rows_dicts:
        if b["categoria"] not in pivot:
            pivot[b["categoria"]] = {m: 0.0 for m in range(1, 13)}
        if b["mese"]:  # monthly
            pivot[b["categoria"]][b["mese"]] += b["importo_budget"]

    oggi = date.today()
    trimestre_corrente = ((oggi.month - 1) // 3) * 3 + 1
    mesi_trimestre = list(range(trimestre_corrente, min(trimestre_corrente + 3, 13)))

    # Show current quarter + total
    rows_data = []
    for cat, label in CATEGORIE_LABEL.items():
        if cat in pivot:
            row = {"Categoria": label}
            for m in mesi_trimestre:
                row[MESI[m - 1][:3]] = pivot[cat][m]
            row["Totale anno"] = sum(pivot[cat].values())
            rows_data.append(row)

    if rows_data:
        df = pd.DataFrame(rows_data)
        st.caption(f"📅 Trimestre {MESI[mesi_trimestre[0]-1]} — {MESI[mesi_trimestre[-1]-1]} {oggi.year}")
        st.dataframe(df, width="stretch", hide_index=True,
                     column_config={**{MESI[m-1][:3]: st.column_config.NumberColumn(format="€ %.0f") for m in mesi_trimestre},
                                    "Totale anno": st.column_config.NumberColumn(format="€ %.0f")})

        # Expandable: all 12 months
        with st.expander("📅 Tutti i mesi", expanded=False):
            full_rows = []
            for cat, label in CATEGORIE_LABEL.items():
                if cat in pivot:
                    row = {"Categoria": label}
                    for m in range(1, 13):
                        row[MESI[m - 1][:3]] = pivot[cat][m]
                    row["Totale"] = sum(pivot[cat].values())
                    full_rows.append(row)
            st.dataframe(pd.DataFrame(full_rows), width="stretch", hide_index=True,
                         column_config={m[:3]: st.column_config.NumberColumn(format="€ %.0f") for m in MESI})

        # Total row
        totali_annuali = {}
        for cat, vals in pivot.items():
            totali_annuali[CATEGORIE_LABEL.get(cat, cat)] = sum(vals.values())
        st.caption(f"📌 **Totale Ricavi:** € {totali_annuali.get('Ricavi', 0):,.0f} | "
                   f"**Costi diretti:** € {sum(totali_annuali.get(l, 0) for l in ['Materiali', 'Lav. esterne', 'Macchinari', 'Manodopera']):,.0f} | "
                   f"**Costi fissi:** € {totali_annuali.get('Costi fissi', 0):,.0f}")


def _tab_modifica_voci(budget_rows_dicts, anno):
    """Edit individual budget lines and add new ones."""
    st.caption("Modifica o elimina le voci di budget esistenti.")

    # Group by category
    from collections import defaultdict
    by_cat = defaultdict(list)
    for b in budget_rows_dicts:
        by_cat[b["categoria"]].append(b)

    for cat, label in CATEGORIE_LABEL.items():
        voci = by_cat.get(cat, [])
        if not voci:
            continue
        with st.expander(f"{label} ({len(voci)} voci)", expanded=False):
            for b in voci:
                c1, c2, c3, c4, c5 = st.columns([3, 2, 1.5, 1, 1])
                with c1:
                    st.write(f"**{b['voce']}**")
                    st.caption(f"Mese: {MESI[b['mese'] - 1] if b['mese'] else 'Annuale'}")
                with c2:
                    nuovo_importo = st.number_input(
                        "€", value=b["importo_budget"], format="%.2f",
                        key=f"budget_{b['id']}", label_visibility="collapsed",
                    )
                    if nuovo_importo != b["importo_budget"]:
                        with get_session() as s:
                            obj = s.get(Budget, b["id"])
                            obj.importo_budget = nuovo_importo
                            s.commit()
                        _cached_budget_rows.clear()
                        _cached_conto_economico.clear()
                        st.rerun()
                with c3:
                    st.write(f"Mese {b['mese']}" if b['mese'] else "Annuale")
                with c4:
                    st.write(f"€ {b['importo_budget']:,.2f}")
                with c5:
                    if st.button("🗑️", key=f"delbudget_{b['id']}"):
                        with get_session() as s:
                            obj = s.get(Budget, b["id"])
                            if obj:
                                s.delete(obj)
                                s.commit()
                        _cached_budget_rows.clear()
                        _cached_conto_economico.clear()
                        st.rerun()

    st.markdown("---")
    _form_nuova_voce(anno)


def _form_nuova_voce(anno):
    """Form to add a single budget line."""
    with st.form("form_nuova_voce_budget"):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            voce = st.text_input("Descrizione voce*")
        with col2:
            cat_default = list(CATEGORIE_LABEL.values())
            cat_sel = st.selectbox("Categoria", cat_default)
            cat_key = [k for k, v in CATEGORIE_LABEL.items() if v == cat_sel][0]
        with col3:
            mese = st.selectbox("Mese", ["Annuale"] + MESI)
        with col4:
            importo = st.number_input("Importo (€)", min_value=0.0, format="%.2f")

        if st.form_submit_button("➕ Aggiungi voce"):
            if voce and importo > 0:
                with get_session() as s:
                    mese_val = MESI.index(mese) + 1 if mese != "Annuale" else None
                    # If monthly category already exists, update instead
                    if mese_val is not None:
                        existing = s.query(Budget).filter(
                            Budget.anno == anno,
                            Budget.mese == mese_val,
                            Budget.categoria == cat_key,
                        ).first()
                        if existing:
                            existing.importo_budget += importo
                            s.commit()
                            st.success(f"Aggiornato '{cat_sel}' mese {mese} a € {existing.importo_budget:,.2f}")
                            st.rerun()
                    s.add(Budget(
                        anno=anno, mese=mese_val,
                        voce=voce, categoria=cat_key,
                        importo_budget=importo,
                    ))
                    s.commit()
                _cached_budget_rows.clear()
                _cached_conto_economico.clear()
                st.success(f"Voce '{voce}' aggiunta.")
                st.rerun()
            else:
                st.error("Descrizione e importo > 0 obbligatori.")


def _tab_budget_vs_actual(anno):
    """Monthly Budget vs Actual comparison."""
    st.caption("Confronta il budget mensile con i dati reali delle commesse chiuse.")

    mese_default = date.today().month
    mese_sel = st.selectbox("Mese", MESI, index=mese_default - 1)
    mese_num = MESI.index(mese_sel) + 1

    with get_session() as s:
        result = budget_vs_actual_mensile(s, anno, mese_num)

    if "warning" in result:
        st.warning(result["warning"])
        return

    if not result.get("righe"):
        st.info("Nessun dato disponibile per questo mese.")
        return

    # Budget vs Actual table
    rows = []
    for r in result["righe"]:
        emoji = "🟢" if r["delta_pct"] >= 0 else "🔴"
        if r["categoria"] == "Ricavi":
            emoji = "🟢" if r["delta"] >= 0 else "🔴"
        else:
            emoji = "🟢" if r["delta"] <= 0 else "🔴"  # costs: under budget is good

        rows.append({
            "Categoria": r["categoria"],
            "Budget (€)": f"{r['budget']:,.0f}",
            "Actual (€)": f"{r['actual']:,.0f}",
            "Δ (€)": f"{r['delta']:+,.0f}",
            "Δ %": f"{r['delta_pct']:+.1f}%",
            "": emoji,
        })

    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    # EBITDA comparison
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("EBITDA Budget", f"€ {result['ebitda_budget']:,.0f}")
    with col2:
        st.metric("EBITDA Actual", f"€ {result['ebitda_actual']:,.0f}")
    with col3:
        delta = result["ebitda_delta"]
        st.metric("Δ EBITDA", f"€ {delta:+,.0f}",
                  delta_color="normal")

    # Waterfall chart
    st.markdown("---")
    st.subheader("Waterfall: Budget → Actual")

    # Build waterfall
    budget_items = []
    actual_items = []
    for r in result["righe"]:
        budget_items.append({"label": r["categoria"], "value": r["budget"]})
        actual_items.append({"label": r["categoria"], "value": r["actual"]})

    df_waterfall = pd.DataFrame({
        "Voce": [bi["label"] for bi in budget_items] + ["EBITDA"],
        "Budget (€)": [bi["value"] for bi in budget_items] + [result["ebitda_budget"]],
        "Actual (€)": [ai["value"] for ai in actual_items] + [result["ebitda_actual"]],
    })

    fig = px.bar(df_waterfall, x="Voce", y=["Budget (€)", "Actual (€)"],
                 barmode="group", title=f"Budget vs Actual — {mese_sel} {anno}")
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    main()
