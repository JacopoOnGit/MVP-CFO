"""Preventivi — calculate job pricing and export quotes."""

import streamlit as st
import pandas as pd
from io import BytesIO

from sqlalchemy.orm import selectinload

from database.connection import get_session
from database.models import Commessa, CommessaMacchinario, CommessaManodopera
from services.costing import calcola_preventivo_completo, calcola_costo_primo
from config import DEFAULT_OVERHEAD_COEFFICIENT, DEFAULT_MARKUP_PERCENT
from style import inject_css


def generate_excel(commessa, preventivo):
    """Generate an Excel file with the quote breakdown."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_summary = pd.DataFrame([
            {"Voce": "Costo Materiali", "Importo (€)": preventivo["materiali"]},
            {"Voce": "Lavorazioni Esterne", "Importo (€)": preventivo["lavorazioni_esterne"]},
            {"Voce": "Costo Macchinari", "Importo (€)": preventivo["macchinari"]},
            {"Voce": "Costo Manodopera", "Importo (€)": preventivo["manodopera"]},
            {"Voce": "TOTALE COSTO PRIMO", "Importo (€)": preventivo["totale_costo_primo"]},
            {"Voce": f"Quota Overhead ({preventivo['coefficiente_overhead']*100:.0f}%)", "Importo (€)": preventivo["quota_overhead"]},
            {"Voce": "COSTO PIENO", "Importo (€)": preventivo["costo_pieno"]},
            {"Voce": f"Markup ({preventivo['markup_percentuale']*100:.0f}%)", "Importo (€)": preventivo["margine"]},
            {"Voce": "PREZZO FINALE", "Importo (€)": preventivo["prezzo_finale"]},
        ])
        df_summary.to_excel(writer, sheet_name="Riepilogo", index=False)

        righe_data = [{"Tipo": r.tipo_riga, "Descrizione": r.descrizione,
                        "Quantità": r.quantita, "U.M.": r.unita_misura,
                        "€/unità": r.costo_unitario, "Totale (€)": r.costo_totale}
                      for r in commessa.righe]
        if righe_data:
            pd.DataFrame(righe_data).to_excel(writer, sheet_name="Dettaglio Righe", index=False)

        mac_data = [{"Macchinario": cm.macchinario.nome, "Ore stimate": cm.ore_stimate,
                      "Tariffa oraria (€/h)": cm.macchinario.tariffa_oraria_calcolata,
                      "Costo totale (€)": (cm.ore_stimate or 0) * cm.macchinario.tariffa_oraria_calcolata}
                    for cm in commessa.macchinari]
        if mac_data:
            pd.DataFrame(mac_data).to_excel(writer, sheet_name="Ore Macchina", index=False)

        man_data = [{"Risorsa": mo.risorsa.nome, "Ore stimate": mo.ore_stimate,
                      "Costo orario (€/h)": mo.risorsa.costo_orario_azienda,
                      "Costo totale (€)": (mo.ore_stimate or 0) * mo.risorsa.costo_orario_azienda}
                    for mo in commessa.manodopera]
        if man_data:
            pd.DataFrame(man_data).to_excel(writer, sheet_name="Manodopera", index=False)

    return output.getvalue()


def main():
    inject_css()
    st.markdown("<h1 style='margin-top:0;'>📐 Calcolo Preventivi</h1>", unsafe_allow_html=True)
    st.caption("Calcola il prezzo di vendita consigliato per ogni commessa e genera il preventivo.")

    with get_session() as session:
        commesse = session.query(Commessa).order_by(Commessa.data_creazione.desc()).all()

    if not commesse:
        st.info("Nessuna commessa registrata. Crea prima una commessa nel modulo Commesse.")
        return

    codici = [c.codice for c in commesse]
    sel_codice = st.selectbox("Seleziona commessa", codici)
    commessa = next((c for c in commesse if c.codice == sel_codice), None)
    if not commessa:
        st.error("Commessa non trovata.")
        return

    col1, col2 = st.columns(2)
    with col1:
        overhead_pct = st.number_input(
            "Coefficiente overhead (%)", min_value=0.0, max_value=100.0,
            value=DEFAULT_OVERHEAD_COEFFICIENT * 100,
            help="Quota costi indiretti allocata sul costo primo.",
        ) / 100.0
    with col2:
        markup_pct = st.number_input(
            "Markup / margine (%)", min_value=0.0, max_value=200.0,
            value=commessa.markup_percentuale * 100 if commessa.markup_percentuale else DEFAULT_MARKUP_PERCENT * 100,
            help="Margine di profitto sul costo pieno.",
        ) / 100.0

    # Reload with eager-loaded relationships
    with get_session() as session:
        c = session.get(
            Commessa, commessa.id,
            options=[
                selectinload(Commessa.cliente),
                selectinload(Commessa.righe),
                selectinload(Commessa.macchinari).selectinload(CommessaMacchinario.macchinario),
                selectinload(Commessa.manodopera).selectinload(CommessaManodopera.risorsa),
            ],
        )
        if not (c and (c.righe or c.macchinari or c.manodopera)):
            st.warning("Aggiungi righe di costo, ore macchina e manodopera nella pagina Commesse per visualizzare il preventivo.")
            return

        try:
            preventivo = calcola_preventivo_completo(c, overhead_pct, markup_pct)
            primo = calcola_costo_primo(c.righe, c.macchinari, c.manodopera)

            st.markdown("---")
            st.subheader(f"📐 Preventivo: {c.codice}")
            st.write(f"**Cliente:** {c.cliente.nome if c.cliente else '—'}")
            st.write(f"**Descrizione:** {c.descrizione or '—'}")

            st.markdown("### Dettaglio costi")
            col_a, col_b, col_c = st.columns(3)

            with col_a:
                with st.container(border=True):
                    st.markdown("##### Costo Primo (diretti)")
                    st.metric("Materiali", f"€ {primo['materiali']:,.0f}")
                    st.metric("Lavorazioni esterne", f"€ {primo['lavorazioni_esterne']:,.0f}")
                    st.metric("Macchinari CNC", f"€ {primo['macchinari']:,.0f}")
                    st.metric("Manodopera diretta", f"€ {primo['manodopera']:,.0f}")
                    st.metric("**Totale Costo Primo**", f"€ {primo['totale_costo_primo']:,.0f}")

            with col_b:
                with st.container(border=True):
                    st.markdown("##### Costo Pieno")
                    st.metric("Quota overhead", f"€ {preventivo['quota_overhead']:,.0f}",
                              f"{preventivo['coefficiente_overhead']*100:.0f}%")
                    st.metric("**Costo Pieno**", f"€ {preventivo['costo_pieno']:,.0f}")

            with col_c:
                with st.container(border=True):
                    st.markdown("##### Prezzo finale")
                    st.metric("Margine", f"€ {preventivo['margine']:,.0f}",
                              f"{preventivo['markup_percentuale']*100:.0f}%")
                    st.metric("💰 **Prezzo**", f"€ {preventivo['prezzo_finale']:,.0f}")

            # Margins analysis
            st.markdown("---")
            col_m1, col_m2, col_m3 = st.columns(3)
            margine_valore = preventivo["prezzo_finale"] - preventivo["costo_pieno"]
            with col_m1:
                st.metric("Margine lordo (€)", f"€ {margine_valore:,.2f}")
            with col_m2:
                margine_lordo_pct = round((margine_valore / preventivo["prezzo_finale"] * 100), 2)
                st.metric("Margine lordo %", f"{margine_lordo_pct:.1f}%")
            with col_m3:
                bep_contrib = round(preventivo["prezzo_finale"] - preventivo["totale_costo_primo"], 2)
                st.metric("Contribuzione a costi fissi", f"€ {bep_contrib:,.2f}")

            # Export
            st.markdown("---")
            excel_data = generate_excel(c, preventivo)
            st.download_button(
                label="📥 Scarica preventivo Excel",
                data=excel_data,
                file_name=f"preventivo_{c.codice}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        except Exception as e:
            st.warning("Errore nel calcolo. Verifica che tutte le righe siano compilate correttamente.")


if __name__ == "__main__":
    main()
