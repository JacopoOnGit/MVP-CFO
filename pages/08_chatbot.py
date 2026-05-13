"""Chatbot CFO — AI orchestratore con widget nativi Streamlit.

Architecture: AI chooses tools → tools return structured data → frontend renders widgets.
The AI only writes a 2-4 sentence executive summary. All numbers come from tool JSON.
"""

import html as _html
import streamlit as st
import plotly.graph_objects as go
from datetime import date

from services.chatbot import chat, check_api_key
from style import inject_css

MESI = ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
        "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"]


# ═══════════════════════════════════════════════════════════════════════════════
# Widget renderers — each ui.type maps to a render function
# ═══════════════════════════════════════════════════════════════════════════════

def _render_tool_result(tr: dict):
    """Render a single tool result as native Streamlit widgets."""
    ui = tr["result"].get("ui", {})
    data = tr["result"].get("data", {})
    uitype = ui.get("type", "")

    if uitype == "kpi_cards":
        kpis = data.get("kpis", [])
        cols = st.columns(len(kpis))
        for i, kpi in enumerate(kpis):
            with cols[i]:
                delta = kpi.get("delta")
                st.metric(kpi["label"], kpi["value"], delta=delta)

    elif uitype == "risk_dashboard":
        risks = data.get("risks", [])
        for r in risks:
            level = r.get("level", "")
            bg = "#dc2626" if "🔴" in level else "#d97706" if "🟡" in level else "#059669"
            st.markdown(f"""
            <div style="background:{bg}10; border-left:3px solid {bg}; border-radius:6px;
                        padding:0.4rem 0.8rem; margin-bottom:0.3rem; font-size:0.8rem;">
                <b style="color:{bg}">{_html.escape(str(level))} {_html.escape(str(r['area']))}</b>: {_html.escape(str(r.get('value','')))}<br>
                <span style="color:#94a3b8; font-size:0.7rem;">{_html.escape(str(r.get('action','')))}</span>
            </div>
            """, unsafe_allow_html=True)
        # Global judgment badge
        gj = data.get("global_judgment", "")
        red = data.get("red_count", 0)
        gcolor = "#ef4444" if red >= 2 else "#f59e0b" if data.get("yellow_count", 0) >= 2 else "#10b981"
        st.markdown(f"""
        <div style="background:{gcolor}15; border:1px solid {gcolor}; border-radius:8px;
                    text-align:center; padding:0.4rem; margin-top:0.5rem; font-weight:600; color:{gcolor};">
            {_html.escape(str(gj))}
        </div>
        """, unsafe_allow_html=True)

    elif uitype == "payment_cycle":
        dso = data.get("dso_giorni", 0); dpo = data.get("dpo_giorni", 0)
        ccc = data.get("ccc_giorni", 0); fabb = data.get("fabbisogno_circolante", 0)
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("DSO (incassi)", f"{dso} gg", delta=None)
        with col2:
            st.metric("DPO (pagamenti)", f"{dpo} gg", delta=None)
        with col3:
            st.metric("CCC (ciclo cassa)", f"{ccc} gg",
                      delta="🔴 Lungo" if ccc > 60 else "🟡 Medio" if ccc > 30 else "🟢 Ok",
                      delta_color="off" if ccc <= 30 else "inverse")
        with col4:
            st.metric("Circolante", f"€ {fabb:,.0f}")
        # Chart
        if data.get("chart"):
            _render_chart(data["chart"])
        # Recommendations
        for rec in data.get("raccomandazioni", []):
            if rec:
                st.caption(f"💡 {rec}")

    elif uitype == "break_even_chart":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Costi fissi/anno", f"€ {data.get('costi_fissi_annuali', 0):,.0f}")
        with col2:
            bep_val = data.get("bep_fatturato_anno")
            st.metric("BEP fatturato", f"€ {bep_val:,.0f}" if bep_val else "N/D")
        with col3:
            ms = data.get("margine_sicurezza_pct", 0)
            st.metric("Margine sicurezza", f"{ms:.1f}%",
                      delta=data.get("giudizio", ""), delta_color="off")
        if data.get("chart"):
            _render_chart(data["chart"])

    elif uitype == "waterfall_chart":
        if data.get("chart"):
            _render_chart(data["chart"])
        # Show delta table
        if data.get("righe"):
            for r in data["righe"][:6]:
                delta = r.get("delta", 0)
                emoji = "🔴" if (r.get("categoria") == "Ricavi" and delta < 0) or \
                                (r.get("categoria") != "Ricavi" and delta > 0) else "🟢"
                st.caption(f"{emoji} **{r['categoria']}**: Budget €{r['budget']:,.0f} → Actual €{r['actual']:,.0f} (Δ {r.get('delta_pct', 0):+.1f}%)")

    elif uitype == "scenario_result":
        col1, col2 = st.columns(2)
        with col1:
            st.metric("EBITDA attuale", data.get("ebitda_originale_label", "€ 0"))
        with col2:
            st.metric("EBITDA scenario", data.get("ebitda_nuovo_label", "€ 0"),
                      delta=data.get("variazione_label", ""))
        st.caption(f"📌 {data.get('scenario', '')}")

    elif uitype == "make_or_buy_result":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Costo interno", f"€ {data.get('costo_interno_lordo', 0):,.0f}")
        with col2:
            st.metric("Prezzo fornitore", f"€ {data.get('prezzo_fornitore', 0):,.0f}")
        with col3:
            diff = data.get("differenza", 0)
            st.metric("Differenza", f"€ {diff:,.0f}",
                      delta="→ BUY" if diff < 0 else "→ MAKE",
                      delta_color="off")
        st.info(f"**{data.get('decisione', '')}**")

    elif uitype == "commessa_detail":
        primo = data.get("costo_primo", {})
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Costo Primo", f"€ {primo.get('totale_costo_primo', 0):,.0f}")
        with col2:
            st.metric("Costo Pieno", f"€ {data.get('costo_pieno', 0):,.0f}")
        with col3:
            st.metric("Prezzo consigliato", f"€ {data.get('prezzo_consigliato', 0):,.0f}")
        with col4:
            mc = data.get("margine_contribuzione", 0)
            st.metric("Margine contrib.", f"€ {mc:,.0f}")

    elif uitype == "fixed_costs":
        cats = data.get("categorie", [])
        for c in cats[:5]:
            st.caption(f"• **{c['nome']}**: €{c['importo']:,.0f}/mese ({c['pct']}%)")
        st.metric("Totale mensile", f"€ {data.get('totale_mensile', 0):,.0f}",
                  f"€ {data.get('totale_annuale', 0):,.0f}/anno")

    elif uitype == "commesse_table":
        commesse_list = data.get("commesse", [])
        for c in commesse_list[:8]:
            ricavo_str = f"€ {c['ricavo']:,.0f}" if c['ricavo'] else "—"
            st.caption(f"**{c['codice']}** [{c['stato']}] — {c['cliente']} | {ricavo_str}")

    elif uitype == "cash_flow":
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Entrate previste", f"€ {data.get('entrate_previste', 0):,.0f}")
        with col2:
            st.metric("Uscite fornitori", f"€ {data.get('uscite_materiali', 0):,.0f}")
        with col3:
            st.metric("Saldo netto", f"€ {data.get('saldo_netto', 0):,.0f}")

    elif uitype == "pnl":
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Ricavi", f"€ {data.get('ricavi', 0):,.0f}")
        with col2:
            st.metric("Costi diretti", f"€ {data.get('costi_diretti', 0):,.0f}")
        with col3:
            st.metric("Costi fissi", f"€ {data.get('costi_fissi', 0):,.0f}")
        with col4:
            st.metric("EBITDA", f"€ {data.get('ebitda', 0):,.0f}",
                      f"{data.get('ebitda_margin', 0)}%")

    elif uitype == "alert":
        if data.get("error"):
            st.warning(data["error"])


def _render_chart(chart: dict):
    """Render Plotly chart inline."""
    ctype = chart.get("type")
    d = chart.get("data", {})

    if ctype == "break_even":
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=d["ricavi"], y=d["ricavi"], mode="lines",
                                 name="Ricavi (45°)", line=dict(color="#10b981", width=2)))
        fig.add_trace(go.Scatter(x=d["ricavi"], y=d["costi_totali"], mode="lines",
                                 name="Costi totali", line=dict(color="#ef4444", width=2)))
        fig.add_trace(go.Scatter(x=d["ricavi"], y=d["costi_fissi"], mode="lines",
                                 name="Costi fissi", line=dict(color="#f59e0b", width=1.5, dash="dash")))
        bep_x = d.get("bep_x", 0)
        if bep_x:
            fig.add_vline(x=bep_x, line_dash="dash", line_color="#94a3b8",
                          annotation_text=f"BEP: €{bep_x:,.0f}")
            fig.add_vrect(x0=0, x1=bep_x, fillcolor="#ef4444", opacity=0.08, line_width=0)
            fig.add_vrect(x0=bep_x, x1=max(d["ricavi"]), fillcolor="#10b981", opacity=0.08, line_width=0)
        fig.update_layout(title="Break-Even", height=300, margin=dict(l=10, r=10, t=35, b=10),
                          template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    elif ctype == "waterfall":
        fig = go.Figure()
        x = list(range(len(d.get("labels", []))))
        fig.add_trace(go.Bar(name="Budget", x=x, y=d.get("budget", []), marker_color="#3b82f6", width=0.35))
        fig.add_trace(go.Bar(name="Actual", x=x, y=d.get("actual", []), marker_color="#10b981", width=0.35))
        fig.update_layout(title=f"Budget vs Actual — {d.get('mese','')} {d.get('anno','')}",
                          height=300, margin=dict(l=10, r=10, t=35, b=10),
                          xaxis=dict(tickmode="array", tickvals=x, ticktext=d.get("labels", [])),
                          barmode="group", template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    elif ctype == "payment_cycle":
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Giorni", x=["DSO", "DPO", "CCC"],
                             y=[d.get("dso", 0), d.get("dpo", 0), d.get("ccc", 0)],
                             marker_color=["#ef4444", "#3b82f6", "#f59e0b"], width=0.5))
        fig.update_layout(title="Ciclo di Cassa", height=250, margin=dict(l=10, r=10, t=35, b=10),
                          template="plotly_dark", yaxis_title="Giorni",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ═══════════════════════════════════════════════════════════════════════════════
# Main page
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    inject_css()
    st.markdown("<h1 style='margin-top:0;'>💬 Assistente CFO Virtuale</h1>", unsafe_allow_html=True)

    if not check_api_key():
        st.warning("⚠️ API key DeepSeek non configurata.")
        return

    if "chatbot_messages" not in st.session_state:
        st.session_state.chatbot_messages = []

    oggi = date.today()
    col_chat, col_side = st.columns([7, 3])

    # ── Right sidebar: quick actions ────────────────────────────────
    with col_side:
        with st.container(border=True):
            st.caption("⚡ **Analisi rapide**")

            if st.button("📊 KPI del mese", use_container_width=True, help="EBITDA, ricavi, commesse attive"):
                _send_message(f"Mostrami i KPI di {MESI[oggi.month-1]} {oggi.year}.")
            if st.button("⚠️ Analisi rischi", use_container_width=True, help="Semafori e raccomandazioni"):
                _send_message("Fai un'analisi completa dei rischi aziendali.")
            if st.button("📉 Scenario crisi", use_container_width=True, help="-20% ricavi, +10% materiali"):
                _send_message("Scenario crisi: -20% ricavi e +10% costi materiali. Impatto su EBITDA?")
            if st.button("🎯 Break-Even", use_container_width=True, help="BEP con diagramma"):
                _send_message("Calcola il break-even col diagramma.")
            if st.button("⚖️ Make-or-Buy", use_container_width=True, help="Produzione interna vs fornitore"):
                _send_message("Analisi make-or-buy per una commessa tipo da €5.000 interni vs €4.500 fornitore.")
            if st.button("💳 Ciclo pagamenti", use_container_width=True, help="DSO, DPO, fabbisogno circolante"):
                _send_message("Analizza DSO, DPO e ciclo di cassa con dettaglio clienti.")

        st.markdown("---")
        if st.button("🗑️ Nuova conversazione", use_container_width=True):
            st.session_state.chatbot_messages = []
            st.rerun()

    # ── Left: chat ──────────────────────────────────────────────────
    with col_chat:
        # Welcome message on first load
        if not st.session_state.chatbot_messages:
            with st.chat_message("assistant"):
                st.markdown("""
                ### 👋 Ciao! Sono il tuo **Assistente CFO Virtuale**.

                Ho già analizzato i tuoi dati aziendali e posso dirti subito:
                - 📊 Come sta andando il mese (KPI, EBITDA, budget)
                - ⚠️ Quali sono i rischi (semafori e raccomandazioni)
                - 📉 Cosa succede in uno scenario di crisi
                - 🎯 A che punto è il break-even
                - 💳 Come stai messo con incassi e pagamenti

                **Prova a chiedermi** _"Come va questo mese?"_ o clicca un'analisi rapida qui a destra 👉
                """)

        for msg in st.session_state.chatbot_messages:
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.markdown(msg["content"])
            else:
                with st.chat_message("assistant"):
                    # Render tool results as native widgets
                    tool_results = msg.get("tool_results", [])
                    for tr in tool_results:
                        ui = tr.get("result", {}).get("ui", {})
                        title = ui.get("title", tr.get("tool", ""))
                        with st.container(border=True):
                            if title:
                                st.caption(f"_{title}_")
                            _render_tool_result(tr)

                    # AI commentary (brief, 2-4 sentences)
                    if msg.get("content"):
                        st.markdown(msg["content"])

        if prompt := st.chat_input("Chiedi qualcosa sulla tua azienda...", key="chatbot_input"):
            _send_message(prompt)


def _send_message(prompt: str):
    st.session_state.chatbot_messages.append({"role": "user", "content": prompt})

    with st.spinner("Consulto il database e analizzo i dati aziendali..."):
        history = [{"role": m["role"], "content": m["content"]}
                   for m in st.session_state.chatbot_messages[-10:]]
        result = chat(prompt, history)

    st.session_state.chatbot_messages.append({
        "role": "assistant",
        "content": result["response"],
        "tool_results": result.get("tool_results", []),
    })
    st.rerun()


if __name__ == "__main__":
    main()
