"""Costi Fissi — full CRUD for fixed costs with edit and delete."""

import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

from database.connection import get_session
from database.models import CostoFisso
from config import CATEGORIE_COSTI_FISSI
from style import inject_css


EDIT_KEY = "edit_costo_fisso"
DEL_PREFIX = "del_cf_"


@st.cache_data(ttl=600, show_spinner=False)
def _cached_costi_fissi() -> list[dict]:
    with get_session() as s:
        return [{"id": cf.id, "descrizione": cf.descrizione, "categoria": cf.categoria,
                 "importo_mensile": cf.importo_mensile, "data_inizio": cf.data_inizio,
                 "data_fine": cf.data_fine, "recurring": cf.recurring}
                for cf in s.query(CostoFisso).order_by(CostoFisso.categoria, CostoFisso.descrizione).all()]


def _render_delete_confirm(obj_id: int):
    state_key = f"{DEL_PREFIX}{obj_id}"
    if state_key not in st.session_state:
        st.session_state[state_key] = False

    if not st.session_state[state_key]:
        if st.button("🗑️", key=f"delbtn_cf_{obj_id}"):
            st.session_state[state_key] = True
            st.rerun()
    else:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("❌ Annulla", key=f"delcancel_cf_{obj_id}"):
                st.session_state[state_key] = False
                st.rerun()
        with c2:
            if st.button("✅ Conferma", key=f"delconf_cf_{obj_id}"):
                with get_session() as s:
                    obj = s.get(CostoFisso, obj_id)
                    if obj:
                        s.delete(obj)
                        s.commit()
                _cached_costi_fissi.clear()
                st.session_state[state_key] = False
                st.success("Costo fisso eliminato.")
                st.rerun()


def main():
    inject_css()
    st.markdown("<h1 style='margin-top:0;'>💰 Costi Fissi</h1>", unsafe_allow_html=True)
    st.caption("Gestisci i costi fissi aziendali: ricorrenti e una-tantum.")

    if EDIT_KEY not in st.session_state:
        st.session_state[EDIT_KEY] = None

    # --- Load all from cache ---
    tutti_cf = _cached_costi_fissi()

    editing_id = st.session_state[EDIT_KEY]
    editing_obj = None
    if editing_id:
        with get_session() as s:
            editing_obj = s.get(CostoFisso, editing_id)

    # --- Create / Edit form ---
    with st.expander("✏️ Modifica costo fisso" if editing_obj else "➕ Nuovo costo fisso",
                     expanded=editing_obj is not None):
        with st.form("form_costo_fisso"):
            col1, col2 = st.columns(2)
            with col1:
                descrizione = st.text_input("Descrizione*",
                                            value=editing_obj.descrizione if editing_obj else "")
                cat_default = CATEGORIE_COSTI_FISSI.index(editing_obj.categoria) if editing_obj and editing_obj.categoria in CATEGORIE_COSTI_FISSI else 0
                categoria = st.selectbox("Categoria", CATEGORIE_COSTI_FISSI, index=cat_default)
                importo = st.number_input("Importo mensile (€)*", min_value=0.0, format="%.2f",
                                          value=editing_obj.importo_mensile if editing_obj else 0.0)
            with col2:
                recurring_default = 0 if (editing_obj and editing_obj.recurring) else 1
                recurring = st.selectbox("Tipo", [True, False],
                                         index=recurring_default,
                                         format_func=lambda x: "🔄 Ricorrente (mensile)" if x else "⚡ Una-tantum")
                data_inizio = st.date_input("Data inizio",
                                            value=editing_obj.data_inizio if (editing_obj and editing_obj.data_inizio) else date.today())
                data_fine = st.date_input("Data fine (opzionale)",
                                          value=editing_obj.data_fine if (editing_obj and editing_obj.data_fine) else None)

            c1, c2 = st.columns(2)
            with c1:
                submitted = st.form_submit_button("💾 Salva modifiche" if editing_obj else "💾 Crea costo fisso")
            with c2:
                if editing_obj and st.form_submit_button("❌ Annulla"):
                    st.session_state[EDIT_KEY] = None
                    st.rerun()

            if submitted:
                if descrizione and importo > 0:
                    with get_session() as s:
                        if editing_obj:
                            obj = s.get(CostoFisso, editing_id)
                            obj.descrizione = descrizione
                            obj.categoria = categoria
                            obj.importo_mensile = importo
                            obj.data_inizio = data_inizio
                            obj.data_fine = data_fine if data_fine else None
                            obj.recurring = recurring
                        else:
                            s.add(CostoFisso(descrizione=descrizione, categoria=categoria,
                                             importo_mensile=importo, data_inizio=data_inizio,
                                             data_fine=data_fine if data_fine else None,
                                             recurring=recurring))
                        s.commit()
                    _cached_costi_fissi.clear()
                    st.session_state[EDIT_KEY] = None
                    st.success(f"Costo fisso '{descrizione}' salvato.")
                    st.rerun()
                else:
                    st.error("Descrizione e importo > 0 obbligatori.")

    # --- Summary KPI ---
    if tutti_cf:
        ricorrenti = [cf for cf in tutti_cf if cf["recurring"]]
        totale_mensile = sum(cf["importo_mensile"] for cf in ricorrenti)
        totale_annuale = totale_mensile * 12

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Totale costi fissi mensili", f"€ {totale_mensile:,.2f}")
        with col2:
            st.metric("Totale costi fissi annuali", f"€ {totale_annuale:,.2f}")
        with col3:
            num_categorie = len(set(cf["categoria"] for cf in tutti_cf))
            st.metric("Categorie", num_categorie)

        st.markdown("---")

        # --- Category breakdown ---
        col_left, col_right = st.columns([3, 2])
        with col_left:
            st.subheader("Dettaglio per categoria")
            df_grouped = (
                pd.DataFrame([
                    {"Categoria": cf["categoria"], "Importo mensile (€)": cf["importo_mensile"]}
                    for cf in tutti_cf
                ])
                .groupby("Categoria")["Importo mensile (€)"].sum()
                .reset_index()
                .assign(**{"%": lambda d: (d["Importo mensile (€)"] / totale_mensile * 100).round(1)})
                .sort_values("Importo mensile (€)", ascending=False)
            )
            st.dataframe(df_grouped, width="stretch")

        with col_right:
            st.subheader("Incidenza %")
            fig = px.bar(df_grouped, x="Categoria", y="%",
                         title="Peso % per categoria", color="%",
                         color_continuous_scale="blues")
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")

        # --- Full list ---
        st.subheader("Elenco completo")
        for cf in tutti_cf:
            with st.container(border=True):
                col1, col2, col3, col4, col5 = st.columns([3, 2, 1.5, 1, 1])
                with col1:
                    st.write(f"**{cf['descrizione']}**")
                    st.caption(f"{cf['categoria']}")
                with col2:
                    tipo = "🔄 Ricorrente" if cf["recurring"] else "⚡ Una-tantum"
                    st.caption(tipo)
                with col3:
                    st.metric("Mensile", f"€ {cf['importo_mensile']:,.0f}")
                with col4:
                    if st.button("✏️", key=f"editbtn_cf_{cf['id']}"):
                        st.session_state[EDIT_KEY] = cf["id"]
                        st.rerun()
                with col5:
                    _render_delete_confirm(cf["id"])
    else:
        st.info("Nessun costo fisso registrato. Aggiungi il primo.")


if __name__ == "__main__":
    main()
