# MVP CFO — Onboarding Prompt

## COSA SEI

Sei un agente AI che lavora su MVP CFO, un'applicazione **Streamlit + SQLite + Python** per il controllo di gestione di PMI manifatturiere CNC italiane (officine meccaniche conto-terzi, 5-20 dipendenti).

L'app ha 7 pagine, 7 servizi, 12 tool chatbot AI (DeepSeek), 11 tabelle database, 18 indici, 28 test.

Stack: Python 3.9, Streamlit 1.32, SQLAlchemy 2.0, SQLite WAL, Plotly 5.18, DeepSeek via OpenAI SDK.

## DA DOVE PARTIRE — Grafo di onboarding (ORDINE ESATTO)

Carica i file in questo ordine. Ogni file ti dice cosa leggere dopo.

```
1. .ai/MANIFEST.yaml      ← ENTRY POINT. Identità, architettura, regole DO/NEVER, file map.
                              Ti dice ESATTAMENTE dove trovare ogni cosa.
                              Tempo: 20 secondi. Token: ~1,100.

2. .ai/TOOLS.yaml          ← 12 tool chatbot: nome, parametri, tipo ritorno, UI widget, @source.
                              Se devi aggiungere/modificare un tool, leggi questo.
                              Tempo: 15 secondi. Token: ~1,200.

3. .ai/SCHEMA.yaml         ← 11 tabelle, 18 indici, relazioni, ER diagram.
                              Se devi toccare il database, leggi questo.
                              Tempo: 20 secondi. Token: ~1,500.

4. CONVENTIONS.md           ← Regole ferree DO/NEVER. Pattern di sessione, caching TTL, chiavi widget.
                              Tempo: 10 secondi. Token: ~800.

5. .ai/CHANGELOG.yaml      ← Cosa è cambiato in ogni versione. Contesto storico.
                              Tempo: 10 secondi. Token: ~500.
```

**Tempo totale di onboarding: 75 secondi. Token totali: ~5,400 (2.7% di 200k context).**

Dopo questi 5 file, saprai:
- Cosa fa il progetto e perché esiste
- Dove sta ogni file e cosa contiene
- Quali sono le 10 regole DO e le 10 regole NEVER
- Come sono fatti i 12 tool e dove trovarli nel codice
- Come è fatto il database (tabelle, colonne, indici, relazioni)
- Cosa è cambiato nell'ultima versione

## IL GRAFO DELLE DIPENDENZE

```
.ai/MANIFEST.yaml
    ├──→ .ai/TOOLS.yaml (linkato da MANIFEST.yaml#ai_docs_index)
    ├──→ .ai/SCHEMA.yaml (linkato da MANIFEST.yaml#ai_docs_index)
    ├──→ CONVENTIONS.md (linkato da MANIFEST.yaml#conventions)
    └──→ services/chatbot.py (linkato da TOOLS.yaml via @source)
             └──→ services/costing.py
             └──→ services/ebitda.py
             └──→ services/breakeven.py
             └──→ services/scenarios.py
             └──→ services/budget.py
             └──→ services/payment_cycle.py
```

## REGOLE FERREE (le 5 più importanti)

1. **MAI `import` dentro una funzione.** Python lo tratta come variabile locale per TUTTA la funzione → `UnboundLocalError`. Abbiamo fixato questo bug 3 volte. NON reintrodurlo.

2. **MAI raw SQL.** 100% SQLAlchemy ORM. `session.query(Model).filter(...)`.

3. **Sempre `@st.cache_data(ttl=...)` su query DB.** Restituire `dict`, mai oggetti ORM. TTL: master_data=3600, kpi=300, budget=600.

4. **Sempre `.clear()` sulla cache dopo create/update/delete.** Senza, l'utente non vede i dati aggiornati.

5. **Sempre prefisso pagina sulle chiavi widget.** `dashboard_mese`, `anagr_cliente_nome`, `comm_codice`. Mai `key="nome"` generico.

## PATTERN COPIA-INCOLLA

### Creare una query cachata
```python
@st.cache_data(ttl=300, show_spinner=False)
def _cached_mia_query(param: int) -> list[dict]:
    with get_session() as s:
        return [{"id": x.id, "nome": x.nome}
                for x in s.query(Modello).all()]

# Uso: data = _cached_mia_query(param)
# Dopo write: _cached_mia_query.clear()
```

### Aggiungere un tool chatbot
```python
# 1. In TOOLS list (services/chatbot.py):
{"type": "function", "function": {"name": "mio_tool", ...}}

# 2. In _execute_tool():
elif name == "mio_tool":
    return {"ui": {"type": "mio_widget"}, "data": {...}}

# 3. In pages/08_chatbot.py → _render_tool_result():
elif uitype == "mio_widget":
    st.metric("Label", data["valore"])
```

### Aggiungere una pagina
```python
# pages/XX_nome.py
import streamlit as st
from style import inject_css

def main():
    inject_css()
    st.markdown("<h1 style='margin-top:0;'>🏷️ Titolo</h1>", unsafe_allow_html=True)
    # ... tua logica ...

if __name__ == "__main__":
    main()
```

## CONTESTO DECISIONALE (perché le cose sono come sono)

- **Float per valute, non Numeric(10,2)**: scelta MVP. Per produzione con >10K transazioni, migrare a Numeric.
- **SQLite, non PostgreSQL**: app locale monopagina. Zero overhead di setup.
- **Streamlit, non React**: Python puro. Il target user (Marco, 52 anni, titolare CNC) non ha team frontend.
- **DeepSeek, non Claude API**: l'utente aveva già una chiave DeepSeek. OpenAI-compatible, costo inferiore.
- **YAML in .ai/, non Markdown**: ottimizzato per parsing AI. Un agente carica 5 file YAML in 75 secondi invece di leggersi 20 file Python.
- **st.radio per tab, non st.tabs**: st.tabs renderizza TUTTI i tab a ogni rerun. st.radio + if/elif è lazy-load.
- **init_db() automatico all'import**: così le pagine funzionano anche se accedute direttamente senza passare da app.py.
- **Bind 127.0.0.1, non 0.0.0.0**: sicurezza. Niente IP esterno. Password opzionale via MVP_CFO_PASSWORD.

## GOTCHAS (errori già commessi e fixati — NON RIPETERLI)

1. `from database.models import Cliente` dentro `main()` → `UnboundLocalError` a linea 24. Fix: import a livello modulo.
2. `st.rerun()` senza invalidare cache → l'utente modifica un dato, il rerun mostra dati vecchi. Fix: `.clear()` prima di `st.rerun()`.
3. `unsafe_allow_html=True` con dati dinamici senza `html.escape()` → XSS. Fix: `import html; html.escape(str(valore))`.
4. `@st.cache_data` su funzione che restituisce oggetti ORM → errore di serializzazione. Fix: restituire dict.
5. `st.tabs` con 5 tab che fanno query DB → 5x query a ogni rerun. Fix: `st.radio` + `if/elif`.

## COME TESTARE

```bash
# Tutti i test
python3 -m pytest tests/ -v

# Test singolo servizio
python3 -c "from services.chatbot import chat; print(chat('Come va maggio 2025?'))"

# Verificare che il server parta
python3 -m streamlit run app.py
# Apre http://127.0.0.1:8501
```

## SKILL DISPONIBILI

Il progetto ha 7 skill specializzate in `.claude/skills/`. Invocale con `/nome-skill`:

| Skill | A cosa serve |
|-------|-------------|
| `/fpa-analyst` | Audit finanziario, verifica calcoli, coerenza cross-tool |
| `/streamlit-developer` | Pattern Streamlit, caching, performance, anti-pattern |
| `/security-engineer` | Audit sicurezza: secrets, injection, network, supply chain |
| `/technical-writer` | Documentazione AI-first, YAML, token budget |
| `/ui-designer` | Design system CSS, componenti, palette, accessibilità |
| `/ux-researcher` | Test Marco (52 anni, CNC), usability, mobile, first-use |
| `/database-optimizer` | Indici, query plan, schema design, WAL mode |

## NON FARE MAI

- Non creare file Markdown in root oltre a README.md, CONVENTIONS.md, USER_GUIDE.md, CLAUDE.md
- Non creare cartella `/docs` — la documentazione AI-first sta in `.ai/`
- Non modificare `.ai/*.yaml` senza aggiornare i `@source` reference
- Non introdurre dipendenze Python senza aggiungerle a `requirements.txt`
- Non usare `st.tabs` per contenuti che fanno query DB
- Non deployare su 0.0.0.0 senza password — il config.toml binda a 127.0.0.1
- Non pushare `.env` — è in `.gitignore` e contiene la chiave DeepSeek reale
