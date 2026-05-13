"""Commesse — create, manage, and track job orders with full CRUD for detail lines."""

import streamlit as st
import pandas as pd
from datetime import date, datetime

from sqlalchemy.orm import selectinload

from database.connection import get_session
from database.models import (
    Commessa, Cliente, CommessaRiga, CommessaMacchinario,
    CommessaManodopera, Materiale, Macchinario, RisorsaUmana, Fornitore,
)
from config import STATI_COMMESSA, ENERGY_COST_PER_KWH
from style import inject_css


def main():
    inject_css()
    st.markdown("<h1 style='margin-top:0;'>📋 Gestione Commesse</h1>", unsafe_allow_html=True)

    # --- Load all lookup data once ---
    with get_session() as session:
        clienti_list = session.query(Cliente).order_by(Cliente.nome).all()
        materiali_list = session.query(Materiale).order_by(Materiale.nome).all()
        macchinari_list = session.query(Macchinario).order_by(Macchinario.nome).all()
        risorse_list = session.query(RisorsaUmana).order_by(RisorsaUmana.nome).all()

        # Load commesse with ALL relationships eager-loaded
        commesse = (
            session.query(Commessa)
            .options(
                selectinload(Commessa.cliente),
                selectinload(Commessa.righe),
                selectinload(Commessa.macchinari).selectinload(CommessaMacchinario.macchinario),
                selectinload(Commessa.manodopera).selectinload(CommessaManodopera.risorsa),
            )
            .order_by(Commessa.data_creazione.desc())
            .all()
        )

    if not clienti_list:
        st.warning("Aggiungi almeno un cliente nella pagina Anagrafiche prima di creare commesse.")
        return

    # --- Create new commessa ---
    with st.expander("➕ Nuova commessa", expanded=len(commesse) == 0):
        with st.form("form_commessa"):
            col1, col2 = st.columns(2)
            with col1:
                codice = st.text_input("Codice commessa*", placeholder="es. COM-2025-005")
                cliente_id = st.selectbox(
                    "Cliente*",
                    options=[(c.id, c.nome) for c in clienti_list],
                    format_func=lambda x: x[1],
                )
            with col2:
                data_consegna = st.date_input("Data consegna prevista")
                descrizione = st.text_area("Descrizione lavorazione")

            # Quick client creation
            with st.expander("➕ Nuovo cliente al volo", expanded=False):
                col_q1, col_q2 = st.columns(2)
                with col_q1:
                    nuovo_nome = st.text_input("Nome cliente", key="q_nome")
                with col_q2:
                    nuova_piva = st.text_input("Partita IVA", key="q_piva")
                if nuovo_nome:
                    st.caption(f"✅ Cliente '{nuovo_nome}' sarà creato insieme alla commessa")

            # Advanced details
            with st.expander("⚙️ Dettagli avanzati", expanded=False):
                col_a1, col_a2, col_a3 = st.columns(3)
                with col_a1:
                    stato = st.selectbox("Stato", STATI_COMMESSA, index=0)
                with col_a2:
                    markup = st.number_input("Markup %", min_value=0.0, max_value=200.0, value=25.0) / 100.0
                with col_a3:
                    ricavo = st.number_input("Ricavo effettivo (€)", min_value=0.0, format="%.2f")

            if st.form_submit_button("💾 Crea commessa", use_container_width=True):
                if codice and cliente_id:
                    with get_session() as s:
                        # Create quick client if needed
                        cid = cliente_id[0]
                        if nuovo_nome:
                            nuovo_c = Cliente(nome=nuovo_nome, partita_iva=nuova_piva or None)
                            s.add(nuovo_c)
                            s.flush()
                            cid = nuovo_c.id
                            st.toast(f"✅ Cliente '{nuovo_nome}' creato al volo", icon="👥")

                        s.add(Commessa(
                            codice=codice,
                            cliente_id=cid,
                            descrizione=descrizione,
                            data_consegna_prevista=data_consegna if data_consegna else None,
                            stato=stato,
                            markup_percentuale=markup,
                            ricavo_effettivo=ricavo if ricavo > 0 else 0.0,
                        ))
                        s.commit()
                    st.success(f"Commessa '{codice}' creata.")
                    st.rerun()
                else:
                    st.error("Codice e cliente obbligatori.")

    if not commesse:
        st.info("Nessuna commessa registrata. Crea la prima.")
        return

    stati_presenti = sorted(set(c.stato for c in commesse))
    filtro_stato = st.multiselect("Filtra per stato", stati_presenti, default=stati_presenti)

    # Pre-build lookup dicts
    mac_opts = {m.nome: m.id for m in macchinari_list}
    ris_opts = {r.nome: r.id for r in risorse_list}
    mat_opts = [m.nome for m in materiali_list]
    mat_by_name = {m.nome: m for m in materiali_list}

    for commessa in [c for c in commesse if c.stato in filtro_stato]:
        with st.expander(f"{commessa.codice} — {commessa.descrizione or 'N/D'} [{commessa.stato}]",
                         expanded=False):
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.write(f"**Cliente:** {commessa.cliente.nome if commessa.cliente else '—'}")
                st.write(f"**Stato:** {commessa.stato}")
            with col2:
                st.write(f"**Creata:** {commessa.data_creazione.strftime('%d/%m/%Y') if commessa.data_creazione else '—'}")
                st.write(f"**Consegna:** {commessa.data_consegna_prevista.strftime('%d/%m/%Y') if commessa.data_consegna_prevista else '—'}")
            with col3:
                st.write(f"**Ricavo:** € {commessa.ricavo_effettivo:,.2f}" if commessa.ricavo_effettivo else "**Ricavo:** —")
                st.write(f"**Markup:** {commessa.markup_percentuale * 100:.0f}%")
            with col4:
                nuovo_stato = st.selectbox(
                    "Aggiorna stato",
                    STATI_COMMESSA,
                    index=STATI_COMMESSA.index(commessa.stato) if commessa.stato in STATI_COMMESSA else 0,
                    key=f"stato_{commessa.id}",
                )
                if nuovo_stato != commessa.stato:
                    with get_session() as s:
                        cm = s.get(Commessa, commessa.id)
                        cm.stato = nuovo_stato
                        s.commit()
                    st.rerun()

            st.markdown("---")

            # Lazy-load: render only the active sub-tab (saves 3 queries per commessa)
            sub_tab_key = f"comm_subtab_{commessa.id}"
            if sub_tab_key not in st.session_state:
                st.session_state[sub_tab_key] = 0
            sub_labels = ["📐 Righe costo", "⚙️ Ore macchina", "👷 Manodopera", "📊 Riepilogo costi"]
            sub_idx = st.radio(
                "Dettaglio", options=list(range(4)), format_func=lambda i: sub_labels[i],
                horizontal=True, key=sub_tab_key, label_visibility="collapsed",
            )

            if sub_idx == 0:
                # ---- Righe costo ----
                st.caption("Aggiungi materiali e lavorazioni esterne")
                col_form, col_list = st.columns([1, 2])

                with col_form:
                    with st.form(f"form_riga_{commessa.id}"):
                        tipo_riga = st.selectbox("Tipo", ["materiale", "lavorazione_esterna"])
                        desc = st.text_input("Descrizione")
                        qty = st.number_input("Quantità", min_value=0.0, value=1.0)
                        um = st.selectbox("U.M.", ["kg", "metri", "pezzi", "litri", "ore"])
                        costo_u = st.number_input("Costo unitario (€)", min_value=0.0, format="%.2f")
                        costo_tot = round(qty * costo_u, 2)

                        materiale_id = None
                        if tipo_riga == "materiale" and materiali_list:
                            mat_sel = st.selectbox(
                                "Materiale (auto-compila prezzo)",
                                ["—"] + mat_opts,
                            )
                            if mat_sel != "—":
                                m_obj = mat_by_name.get(mat_sel)
                                if m_obj:
                                    materiale_id = m_obj.id
                                    st.caption(f"Prezzo listino: €{m_obj.costo_unitario:.2f}/{m_obj.unita_misura}, spreco: {m_obj.spreco_percentuale_default:.0f}%")

                        if st.form_submit_button("Aggiungi riga"):
                            with get_session() as s:
                                s.add(CommessaRiga(
                                    commessa_id=commessa.id, tipo_riga=tipo_riga,
                                    descrizione=desc, quantita=qty, unita_misura=um,
                                    costo_unitario=costo_u, costo_totale=costo_tot,
                                    materiale_id=materiale_id,
                                ))
                                s.commit()
                            st.rerun()

                with col_list:
                    righe = [r for r in commessa.righe]
                    if righe:
                        for r in righe:
                            c1, c2 = st.columns([6, 1])
                            with c1:
                                st.caption(f"{r.tipo_riga}: {r.descrizione} — {r.quantita} {r.unita_misura} × €{r.costo_unitario:.2f} = **€{r.costo_totale:.2f}**")
                            with c2:
                                if st.button("🗑️", key=f"delriga_{r.id}"):
                                    with get_session() as s2:
                                        obj = s2.get(CommessaRiga, r.id)
                                        if obj:
                                            s2.delete(obj)
                                            s2.commit()
                                    st.rerun()
                    else:
                        st.info("Nessuna riga costo.")

            # ---- Ore macchina ----
            elif sub_idx == 1:
                col_form, col_list = st.columns([1, 2])
                with col_form:
                    if not macchinari_list:
                        st.warning("Aggiungi macchinari in Anagrafiche.")
                    else:
                        with st.form(f"form_macch_{commessa.id}"):
                            mac_sel = st.selectbox("Macchinario", list(mac_opts.keys()))
                            ore_st = st.number_input("Ore stimate", min_value=0.0, value=1.0)
                            ore_eff = st.number_input("Ore effettive", min_value=0.0, value=0.0)
                            if st.form_submit_button("Aggiungi"):
                                with get_session() as s2:
                                    s2.add(CommessaMacchinario(
                                        commessa_id=commessa.id,
                                        macchinario_id=mac_opts[mac_sel],
                                        ore_stimate=ore_st,
                                        ore_effettive=ore_eff if ore_eff > 0 else 0.0,
                                    ))
                                    s2.commit()
                                st.rerun()

                with col_list:
                    mac_righe = [cm for cm in commessa.macchinari]
                    if mac_righe:
                        for cm in mac_righe:
                            c1, c2 = st.columns([6, 1])
                            with c1:
                                tariffa = cm.macchinario.tariffa_oraria_calcolata
                                costo_st = (cm.ore_stimate or 0) * tariffa
                                st.caption(f"**{cm.macchinario.nome}** — {cm.ore_stimate}h stimate @ €{tariffa:.2f}/h = €{costo_st:.2f}")
                            with c2:
                                if st.button("🗑️", key=f"delmac_{cm.id}"):
                                    with get_session() as s2:
                                        obj = s2.get(CommessaMacchinario, cm.id)
                                        if obj:
                                            s2.delete(obj)
                                            s2.commit()
                                    st.rerun()
                    else:
                        st.info("Nessuna ora macchina registrata.")

            # ---- Manodopera ----
            elif sub_idx == 2:
                col_form, col_list = st.columns([1, 2])
                with col_form:
                    if not risorse_list:
                        st.warning("Aggiungi risorse in Anagrafiche.")
                    else:
                        with st.form(f"form_manod_{commessa.id}"):
                            ris_sel = st.selectbox("Risorsa", list(ris_opts.keys()))
                            ore_st = st.number_input("Ore stimate", min_value=0.0, value=1.0, key=f"ore_st_m_{commessa.id}")
                            ore_eff = st.number_input("Ore effettive", min_value=0.0, value=0.0, key=f"ore_eff_m_{commessa.id}")
                            if st.form_submit_button("Aggiungi"):
                                with get_session() as s2:
                                    s2.add(CommessaManodopera(
                                        commessa_id=commessa.id,
                                        risorsa_id=ris_opts[ris_sel],
                                        ore_stimate=ore_st,
                                        ore_effettive=ore_eff if ore_eff > 0 else 0.0,
                                    ))
                                    s2.commit()
                                st.rerun()

                with col_list:
                    man_righe = [mo for mo in commessa.manodopera]
                    if man_righe:
                        for mo in man_righe:
                            c1, c2 = st.columns([6, 1])
                            with c1:
                                costo_st = (mo.ore_stimate or 0) * mo.risorsa.costo_orario_azienda
                                st.caption(f"**{mo.risorsa.nome}** — {mo.ore_stimate}h stimate @ €{mo.risorsa.costo_orario_azienda:.2f}/h = €{costo_st:.2f}")
                            with c2:
                                if st.button("🗑️", key=f"delman_{mo.id}"):
                                    with get_session() as s2:
                                        obj = s2.get(CommessaManodopera, mo.id)
                                        if obj:
                                            s2.delete(obj)
                                            s2.commit()
                                    st.rerun()
                    else:
                        st.info("Nessuna manodopera registrata.")

            # ---- Riepilogo costi ----
            elif sub_idx == 3:
                import services.costing as _costing
                import services.ebitda as _ebitda

                if commessa.righe or commessa.macchinari or commessa.manodopera:
                    try:
                        preventivo = _costing.calcola_preventivo_completo(commessa)
                        primo = _costing.calcola_costo_primo(commessa.righe, commessa.macchinari, commessa.manodopera)
                        ebitda_data = _ebitda.ebitda_commessa(commessa) if commessa.ricavo_effettivo else None

                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.markdown("**Costo Primo (diretti)**")
                            st.write(f"- Materiali: € {primo['materiali']:,.2f}")
                            st.write(f"- Lavorazioni esterne: € {primo['lavorazioni_esterne']:,.2f}")
                            st.write(f"- Macchinari: € {primo['macchinari']:,.2f}")
                            st.write(f"- Manodopera: € {primo['manodopera']:,.2f}")
                            st.markdown(f"**Totale Costo Primo: € {primo['totale_costo_primo']:,.2f}**")

                        with col_b:
                            st.markdown("**Costo Pieno e Prezzo**")
                            st.write(f"- Quota overhead ({preventivo['coefficiente_overhead']*100:.0f}%): € {preventivo['quota_overhead']:,.2f}")
                            st.write(f"- Costo pieno: € {preventivo['costo_pieno']:,.2f}")
                            st.write(f"- Markup ({preventivo['markup_percentuale']*100:.0f}%): € {preventivo['margine']:,.2f}")
                            st.markdown(f"### Prezzo consigliato: € {preventivo['prezzo_finale']:,.2f}")

                        if ebitda_data:
                            st.markdown("---")
                            col_c, col_d = st.columns(2)
                            with col_c:
                                st.metric("EBITDA commessa", f"€ {ebitda_data['ebitda']:,.2f}")
                            with col_d:
                                st.metric("EBITDA margin", f"{ebitda_data['ebitda_margin_pct']:.1f}%")
                    except Exception:
                        st.info("Aggiungi righe di costo, ore macchina e manodopera.")
                else:
                    st.info("Aggiungi righe di costo, ore macchina e manodopera per visualizzare il riepilogo.")


if __name__ == "__main__":
    main()
