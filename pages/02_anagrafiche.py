"""Anagrafiche — full CRUD for all master data entities."""

import streamlit as st

from database.connection import get_session
from database.models import Cliente, Fornitore, Materiale, Macchinario, RisorsaUmana
from config import TIPI_MACCHINARI, ENERGY_COST_PER_KWH
from style import inject_css


TABS = ["Clienti", "Fornitori", "Materiali", "Macchinari CNC", "Risorse umane"]

# ═══════════════════════════════════════════════════════════════════════════════
# Cached data layer — master data changes rarely, TTL 1 hour
# ═══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=3600, show_spinner=False)
def _cached_clienti() -> list[dict]:
    with get_session() as s:
        return [{"id": c.id, "nome": c.nome, "partita_iva": c.partita_iva or "—",
                 "telefono": c.telefono or "—", "email": c.email or "—",
                 "indirizzo": c.indirizzo, "note": c.note, "giorni_dilazione": c.giorni_dilazione or 60}
                for c in s.query(Cliente).order_by(Cliente.nome).all()]

@st.cache_data(ttl=3600, show_spinner=False)
def _cached_fornitori() -> list[dict]:
    with get_session() as s:
        return [{"id": f.id, "nome": f.nome, "partita_iva": f.partita_iva or "—",
                 "categoria": f.categoria, "telefono": f.telefono or "—",
                 "email": f.email or "—", "note": f.note, "giorni_pagamento": f.giorni_pagamento or 60}
                for f in s.query(Fornitore).order_by(Fornitore.nome).all()]

@st.cache_data(ttl=3600, show_spinner=False)
def _cached_materiali() -> list[dict]:
    with get_session() as s:
        return [{"id": m.id, "nome": m.nome, "tipo": m.tipo, "unita_misura": m.unita_misura,
                 "costo_unitario": m.costo_unitario, "spreco": m.spreco_percentuale_default or 0.0,
                 "fornitore_id": m.fornitore_id}
                for m in s.query(Materiale).order_by(Materiale.nome).all()]

@st.cache_data(ttl=3600, show_spinner=False)
def _cached_macchinari() -> list[dict]:
    with get_session() as s:
        return [{"id": m.id, "nome": m.nome, "tipo_cnc": m.tipo_cnc,
                 "costo_acquisto": m.costo_acquisto, "anni_ammortamento": m.anni_ammortamento,
                 "potenza_kw": m.potenza_kw, "costo_manutenzione_annuo": m.costo_manutenzione_annuo,
                 "costo_utensili_annuo": m.costo_utensili_annuo, "ore_anno_stimate": m.ore_anno_stimate,
                 "tariffa_oraria": m.tariffa_oraria_calcolata}
                for m in s.query(Macchinario).order_by(Macchinario.nome).all()]

@st.cache_data(ttl=3600, show_spinner=False)
def _cached_risorse() -> list[dict]:
    with get_session() as s:
        return [{"id": r.id, "nome": r.nome, "ruolo": r.ruolo,
                 "costo_orario_azienda": r.costo_orario_azienda,
                 "ore_lavorative_anno": r.ore_lavorative_anno}
                for r in s.query(RisorsaUmana).order_by(RisorsaUmana.nome).all()]

EDIT_PREFIX = "edit_"
DEL_PREFIX = "del_confirm_"

MODEL_MAP = {
    "cliente": Cliente,
    "fornitore": Fornitore,
    "materiale": Materiale,
    "macchinario": Macchinario,
    "risorsa": RisorsaUmana,
}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _render_delete_confirm(entity_type: str, obj_id: int):
    """Render a two-click delete: first click sets session state, second confirms."""
    state_key = f"{DEL_PREFIX}{entity_type}_{obj_id}"
    if state_key not in st.session_state:
        st.session_state[state_key] = False

    if not st.session_state[state_key]:
        if st.button("🗑️", key=f"delbtn_{entity_type}_{obj_id}"):
            st.session_state[state_key] = True
            st.rerun()
    else:
        c1, c2 = st.columns(2)
        with c1:
            if st.button("❌ Annulla", key=f"delcancel_{entity_type}_{obj_id}"):
                st.session_state[state_key] = False
                st.rerun()
        with c2:
            if st.button("✅ Conferma", key=f"delconf_{entity_type}_{obj_id}"):
                model_cls = MODEL_MAP[entity_type]
                with get_session() as s:
                    obj = s.get(model_cls, obj_id)
                    if obj:
                        s.delete(obj)
                        s.commit()
                        # Clear relevant cache
                        if entity_type == "cliente": _cached_clienti.clear()
                        elif entity_type == "fornitore": _cached_fornitori.clear()
                        elif entity_type == "materiale": _cached_materiali.clear()
                        elif entity_type == "macchinario": _cached_macchinari.clear()
                        elif entity_type == "risorsa": _cached_risorse.clear()
                st.session_state[state_key] = False
                st.success("Eliminato.")
                st.rerun()


def _render_edit_button(entity_type: str, obj_id: int):
    """Toggle edit mode for a record."""
    edit_key = f"{EDIT_PREFIX}{entity_type}"
    if edit_key not in st.session_state:
        st.session_state[edit_key] = None
    if st.button("✏️", key=f"editbtn_{entity_type}_{obj_id}"):
        st.session_state[edit_key] = obj_id
        st.rerun()


# ---------------------------------------------------------------------------
# Clienti
# ---------------------------------------------------------------------------

def tab_clienti():
    st.subheader("👥 Gestione Clienti")
    edit_key = f"{EDIT_PREFIX}cliente"

    clienti_list = _cached_clienti()

    # --- Create / Edit form ---
    editing_id = st.session_state.get(edit_key)
    editing_obj = None
    if editing_id:
        with get_session() as s:
            editing_obj = s.get(Cliente, editing_id)

    with st.expander("✏️ Modifica cliente" if editing_obj else "➕ Nuovo cliente",
                     expanded=(editing_obj is not None) or len(clienti_list) == 0):
        with st.form("form_cliente"):
            nome = st.text_input("Nome azienda*", max_chars=200, value=editing_obj.nome if editing_obj else "")
            piva = st.text_input("Partita IVA", max_chars=16, value=editing_obj.partita_iva if editing_obj else "")
            indirizzo = st.text_input("Indirizzo", max_chars=300, value=editing_obj.indirizzo if editing_obj else "")
            telefono = st.text_input("Telefono", max_chars=50, value=editing_obj.telefono if editing_obj else "")
            email = st.text_input("Email", max_chars=200, value=editing_obj.email if editing_obj else "")
            note = st.text_area("Note", value=editing_obj.note if editing_obj else "")
            giorni_dil = st.number_input("Giorni dilazione media (gg)", min_value=0, max_value=365,
                                         value=editing_obj.giorni_dilazione if editing_obj else 60)

            c1, c2 = st.columns(2)
            with c1:
                submitted = st.form_submit_button("💾 Salva" if editing_obj else "💾 Crea")
            with c2:
                if editing_obj and st.form_submit_button("❌ Annulla"):
                    st.session_state[edit_key] = None
                    st.rerun()

            if submitted:
                if nome:
                    with get_session() as s:
                        if editing_obj:
                            obj = s.get(Cliente, editing_id)
                            obj.nome = nome
                            obj.partita_iva = piva
                            obj.indirizzo = indirizzo
                            obj.telefono = telefono
                            obj.email = email
                            obj.note = note
                            obj.giorni_dilazione = giorni_dil
                        else:
                            s.add(Cliente(nome=nome, partita_iva=piva, indirizzo=indirizzo,
                                          telefono=telefono, email=email, note=note,
                                          giorni_dilazione=giorni_dil))
                        s.commit()
                    _cached_clienti.clear()
                    st.session_state[edit_key] = None
                    st.success(f"Cliente '{nome}' salvato.")
                    st.rerun()
                else:
                    st.error("Nome azienda obbligatorio.")

    # --- List ---
    if clienti_list:
        for c in clienti_list:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{c['nome']}**")
                    st.caption(f"P.IVA: {c['partita_iva']} | Dilazione: {c['giorni_dilazione']}gg")
                with col2:
                    st.caption(f"📞 {c['telefono']} | ✉️ {c['email']}")
                with col3:
                    _render_edit_button("cliente", c["id"])
                with col4:
                    _render_delete_confirm("cliente", c["id"])
    else:
        st.info("Nessun cliente registrato.")


# ---------------------------------------------------------------------------
# Fornitori
# ---------------------------------------------------------------------------

def tab_fornitori():
    st.subheader("🏭 Gestione Fornitori")
    edit_key = f"{EDIT_PREFIX}fornitore"

    fornitori_list = _cached_fornitori()

    editing_id = st.session_state.get(edit_key)
    editing_obj = None
    if editing_id:
        with get_session() as s:
            editing_obj = s.get(Fornitore, editing_id)

    with st.expander("✏️ Modifica fornitore" if editing_obj else "➕ Nuovo fornitore",
                     expanded=(editing_obj is not None) or len(fornitori_list) == 0):
        with st.form("form_fornitore"):
            nome = st.text_input("Nome fornitore*", max_chars=200, value=editing_obj.nome if editing_obj else "")
            piva = st.text_input("Partita IVA", max_chars=16, value=editing_obj.partita_iva if editing_obj else "")
            cat_opts = ["materie_prime", "lavorazioni_esterne", "servizi"]
            cat_default = cat_opts.index(editing_obj.categoria) if editing_obj and editing_obj.categoria in cat_opts else 0
            categoria = st.selectbox("Categoria", cat_opts, index=cat_default)
            telefono = st.text_input("Telefono", value=editing_obj.telefono if editing_obj else "")
            email = st.text_input("Email", value=editing_obj.email if editing_obj else "")
            note = st.text_area("Note", value=editing_obj.note if editing_obj else "")
            giorni_pag = st.number_input("Giorni pagamento medi (gg)", min_value=0, max_value=365,
                                         value=editing_obj.giorni_pagamento if editing_obj else 60)

            c1, c2 = st.columns(2)
            with c1:
                submitted = st.form_submit_button("💾 Salva" if editing_obj else "💾 Crea")
            with c2:
                if editing_obj and st.form_submit_button("❌ Annulla"):
                    st.session_state[edit_key] = None
                    st.rerun()

            if submitted:
                if nome:
                    with get_session() as s:
                        if editing_obj:
                            obj = s.get(Fornitore, editing_id)
                            obj.nome = nome
                            obj.partita_iva = piva
                            obj.categoria = categoria
                            obj.telefono = telefono
                            obj.email = email
                            obj.note = note
                            obj.giorni_pagamento = giorni_pag
                        else:
                            s.add(Fornitore(nome=nome, partita_iva=piva, categoria=categoria,
                                            telefono=telefono, email=email, note=note,
                                            giorni_pagamento=giorni_pag))
                        s.commit()
                    _cached_fornitori.clear()
                    st.session_state[edit_key] = None
                    st.success(f"Fornitore '{nome}' salvato.")
                    st.rerun()
                else:
                    st.error("Nome fornitore obbligatorio.")

    if fornitori_list:
        for f in fornitori_list:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{f['nome']}**")
                    st.caption(f"{f['categoria']} | Pagamento: {f['giorni_pagamento']}gg")
                with col2:
                    st.caption(f"📞 {f['telefono']} | ✉️ {f['email']}")
                with col3:
                    _render_edit_button("fornitore", f["id"])
                with col4:
                    _render_delete_confirm("fornitore", f["id"])
    else:
        st.info("Nessun fornitore registrato.")


# ---------------------------------------------------------------------------
# Materiali
# ---------------------------------------------------------------------------

def tab_materiali():
    st.subheader("🧱 Gestione Materiali")
    edit_key = f"{EDIT_PREFIX}materiale"

    materiali_list = _cached_materiali()
    fornitori_list = _cached_fornitori()
    fornitori_opts = {f["id"]: f["nome"] for f in fornitori_list}

    editing_id = st.session_state.get(edit_key)
    editing_obj = None
    if editing_id:
        with get_session() as s:
            editing_obj = s.get(Materiale, editing_id)

    with st.expander("✏️ Modifica materiale" if editing_obj else "➕ Nuovo materiale",
                     expanded=(editing_obj is not None) or len(materiali_list) == 0):
        with st.form("form_materiale"):
            nome = st.text_input("Nome materiale*", value=editing_obj.nome if editing_obj else "")
            tipi = ["acciaio", "alluminio", "lega", "plastica", "altro"]
            tipo_default = tipi.index(editing_obj.tipo) if editing_obj and editing_obj.tipo in tipi else 0
            tipo = st.selectbox("Tipo", tipi, index=tipo_default)
            um_opts = ["kg", "metri", "pezzi", "litri"]
            um_default = um_opts.index(editing_obj.unita_misura) if editing_obj and editing_obj.unita_misura in um_opts else 0
            unita = st.selectbox("Unità di misura", um_opts, index=um_default)
            costo = st.number_input("Costo unitario (€)", min_value=0.0, format="%.2f",
                                    value=editing_obj.costo_unitario if editing_obj else 0.0)
            fornitore_opts_list = ["—"] + list(fornitori_opts.values())
            fk_default = 0
            if editing_obj and editing_obj.fornitore_id and editing_obj.fornitore_id in fornitori_opts:
                fk_default = list(fornitori_opts.keys()).index(editing_obj.fornitore_id) + 1
            fornitore_nome = st.selectbox("Fornitore", fornitore_opts_list, index=fk_default)
            spreco = st.number_input("Spreco % default", min_value=0.0, max_value=50.0,
                                     value=editing_obj.spreco_percentuale_default if editing_obj else 4.0)

            c1, c2 = st.columns(2)
            with c1:
                submitted = st.form_submit_button("💾 Salva" if editing_obj else "💾 Crea")
            with c2:
                if editing_obj and st.form_submit_button("❌ Annulla"):
                    st.session_state[edit_key] = None
                    st.rerun()

            if submitted:
                if nome:
                    with get_session() as s:
                        f_id = None
                        if fornitore_nome != "—":
                            for k, v in fornitori_opts.items():
                                if v == fornitore_nome:
                                    f_id = k
                                    break
                        if editing_obj:
                            obj = s.get(Materiale, editing_id)
                            obj.nome = nome
                            obj.tipo = tipo
                            obj.unita_misura = unita
                            obj.costo_unitario = costo
                            obj.fornitore_id = f_id
                            obj.spreco_percentuale_default = spreco
                        else:
                            s.add(Materiale(nome=nome, tipo=tipo, unita_misura=unita,
                                            costo_unitario=costo, fornitore_id=f_id,
                                            spreco_percentuale_default=spreco))
                        s.commit()
                    _cached_materiali.clear()
                    st.session_state[edit_key] = None
                    st.success(f"Materiale '{nome}' salvato.")
                    st.rerun()
                else:
                    st.error("Nome materiale obbligatorio.")

    if materiali_list:
        for m in materiali_list:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{m['nome']}**")
                    st.caption(f"{m['tipo']} — {m['unita_misura']}")
                with col2:
                    st.metric("Costo", f"€ {m['costo_unitario']:.2f}/{m['unita_misura']}", f"Spreco {m['spreco']:.0f}%")
                with col3:
                    _render_edit_button("materiale", m["id"])
                with col4:
                    _render_delete_confirm("materiale", m["id"])
    else:
        st.info("Nessun materiale registrato.")


# ---------------------------------------------------------------------------
# Macchinari
# ---------------------------------------------------------------------------

def tab_macchinari():
    st.subheader("⚙️ Macchinari CNC")
    edit_key = f"{EDIT_PREFIX}macchinario"

    macchinari_list = _cached_macchinari()

    editing_id = st.session_state.get(edit_key)
    editing_obj = None
    if editing_id:
        with get_session() as s:
            editing_obj = s.get(Macchinario, editing_id)

    with st.expander("✏️ Modifica macchinario" if editing_obj else "➕ Nuovo macchinario",
                     expanded=(editing_obj is not None) or len(macchinari_list) == 0):
        with st.form("form_macchinario"):
            nome = st.text_input("Nome macchinario*", value=editing_obj.nome if editing_obj else "")
            tipo_default = TIPI_MACCHINARI.index(editing_obj.tipo_cnc) if editing_obj and editing_obj.tipo_cnc in TIPI_MACCHINARI else 0
            tipo = st.selectbox("Tipo CNC", TIPI_MACCHINARI, index=tipo_default)
            col1, col2 = st.columns(2)
            with col1:
                costo_acquisto = st.number_input("Costo acquisto (€)", min_value=0.0, format="%.2f",
                                                 value=editing_obj.costo_acquisto if editing_obj else 0.0)
                anni_amm = st.number_input("Anni ammortamento", min_value=1, max_value=20,
                                           value=editing_obj.anni_ammortamento if editing_obj else 10)
                potenza = st.number_input("Potenza (kW)", min_value=0.0,
                                          value=editing_obj.potenza_kw if editing_obj else 10.0)
            with col2:
                manutenzione = st.number_input("Manutenzione annua (€)", min_value=0.0, format="%.2f",
                                               value=editing_obj.costo_manutenzione_annuo if editing_obj else 0.0)
                utensili = st.number_input("Utensili annui (€)", min_value=0.0, format="%.2f",
                                           value=editing_obj.costo_utensili_annuo if editing_obj else 0.0)
                ore_anno = st.number_input("Ore/anno stimate", min_value=100, max_value=4000,
                                           value=editing_obj.ore_anno_stimate if editing_obj else 1800)

            c1, c2 = st.columns(2)
            with c1:
                submitted = st.form_submit_button("💾 Salva" if editing_obj else "💾 Crea")
            with c2:
                if editing_obj and st.form_submit_button("❌ Annulla"):
                    st.session_state[edit_key] = None
                    st.rerun()

            if submitted:
                if nome:
                    with get_session() as s:
                        if editing_obj:
                            m = s.get(Macchinario, editing_id)
                            m.nome = nome
                            m.tipo_cnc = tipo
                            m.costo_acquisto = costo_acquisto
                            m.anni_ammortamento = anni_amm
                            m.potenza_kw = potenza
                            m.costo_manutenzione_annuo = manutenzione
                            m.costo_utensili_annuo = utensili
                            m.ore_anno_stimate = ore_anno
                        else:
                            m = Macchinario(nome=nome, tipo_cnc=tipo, costo_acquisto=costo_acquisto,
                                            anni_ammortamento=anni_amm, potenza_kw=potenza,
                                            costo_manutenzione_annuo=manutenzione,
                                            costo_utensili_annuo=utensili, ore_anno_stimate=ore_anno)
                            s.add(m)
                        m.tariffa_oraria_calcolata = m.calcola_tariffa_oraria(ENERGY_COST_PER_KWH)
                        s.commit()
                    _cached_macchinari.clear()
                    st.session_state[edit_key] = None
                    st.success(f"Macchinario '{nome}' salvato. Tariffa: €{m.tariffa_oraria_calcolata:.2f}/h")
                    st.rerun()
                else:
                    st.error("Nome macchinario obbligatorio.")

    if macchinari_list:
        for m in macchinari_list:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{m['nome']}**")
                    st.caption(f"{m['tipo_cnc']} — {m['potenza_kw']} kW | {m['ore_anno_stimate']} h/anno")
                with col2:
                    st.metric("Tariffa", f"€ {m['tariffa_oraria']:.2f}/h")
                with col3:
                    _render_edit_button("macchinario", m["id"])
                with col4:
                    _render_delete_confirm("macchinario", m["id"])
    else:
        st.info("Nessun macchinario registrato.")


# ---------------------------------------------------------------------------
# Risorse umane
# ---------------------------------------------------------------------------

def tab_risorse():
    st.subheader("👷 Risorse Umane")
    edit_key = f"{EDIT_PREFIX}risorsa"

    risorse_list = _cached_risorse()

    editing_id = st.session_state.get(edit_key)
    editing_obj = None
    if editing_id:
        with get_session() as s:
            editing_obj = s.get(RisorsaUmana, editing_id)

    with st.expander("✏️ Modifica risorsa" if editing_obj else "➕ Nuova risorsa",
                     expanded=(editing_obj is not None) or len(risorse_list) == 0):
        with st.form("form_risorsa"):
            nome = st.text_input("Nome e cognome*", value=editing_obj.nome if editing_obj else "")
            ruoli = ["operatore_cnc", "programmatore", "caporeparto", "altro"]
            ruolo_default = ruoli.index(editing_obj.ruolo) if editing_obj and editing_obj.ruolo in ruoli else 0
            ruolo = st.selectbox("Ruolo", ruoli, index=ruolo_default)
            costo = st.number_input("Costo orario aziendale (€)", min_value=0.0, format="%.2f",
                                    value=editing_obj.costo_orario_azienda if editing_obj else 25.0)
            ore_anno = st.number_input("Ore lavorative/anno", min_value=100, max_value=3000,
                                       value=editing_obj.ore_lavorative_anno if editing_obj else 1760)

            c1, c2 = st.columns(2)
            with c1:
                submitted = st.form_submit_button("💾 Salva" if editing_obj else "💾 Crea")
            with c2:
                if editing_obj and st.form_submit_button("❌ Annulla"):
                    st.session_state[edit_key] = None
                    st.rerun()

            if submitted:
                if nome:
                    with get_session() as s:
                        if editing_obj:
                            obj = s.get(RisorsaUmana, editing_id)
                            obj.nome = nome
                            obj.ruolo = ruolo
                            obj.costo_orario_azienda = costo
                            obj.ore_lavorative_anno = ore_anno
                        else:
                            s.add(RisorsaUmana(nome=nome, ruolo=ruolo,
                                              costo_orario_azienda=costo,
                                              ore_lavorative_anno=ore_anno))
                        s.commit()
                    _cached_risorse.clear()
                    st.session_state[edit_key] = None
                    st.success(f"Risorsa '{nome}' salvata.")
                    st.rerun()
                else:
                    st.error("Nome obbligatorio.")

    if risorse_list:
        for r in risorse_list:
            with st.container(border=True):
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{r['nome']}**")
                    st.caption(f"{r['ruolo']} | {r['ore_lavorative_anno']} h/anno")
                with col2:
                    st.metric("Costo", f"€ {r['costo_orario_azienda']:.2f}/h")
                with col3:
                    _render_edit_button("risorsa", r["id"])
                with col4:
                    _render_delete_confirm("risorsa", r["id"])
    else:
        st.info("Nessuna risorsa registrata.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    inject_css()
    st.markdown("<h1 style='margin-top:0;'>👥 Anagrafiche</h1>", unsafe_allow_html=True)

    # True lazy-load: st.tabs renders ALL tabs every time.
    # Workaround: st.radio as tab selector → only the selected tab's code executes.
    if "anagr_tab" not in st.session_state:
        st.session_state.anagr_tab = 0

    tab_idx = st.radio(
        "Seleziona sezione",
        options=list(range(len(TABS))),
        format_func=lambda i: TABS[i],
        horizontal=True,
        key="anagr_tab",
        label_visibility="collapsed",
    )

    st.markdown("---")
    if tab_idx == 0:
        tab_clienti()
    elif tab_idx == 1:
        tab_fornitori()
    elif tab_idx == 2:
        tab_materiali()
    elif tab_idx == 3:
        tab_macchinari()
    elif tab_idx == 4:
        tab_risorse()


if __name__ == "__main__":
    main()
