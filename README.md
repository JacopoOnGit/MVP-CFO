# MVP CFO — Virtual CFO Assistant for Italian CNC SMEs

> Streamlit + SQLite + AI. Turns job cost data into actionable financial intelligence.

**Quick start**: `pip install -r requirements.txt && streamlit run app.py`

## For AI Agents

→ [`.ai/MANIFEST.yaml`](.ai/MANIFEST.yaml) — Project identity, architecture, conventions, file map.  
→ [`.ai/TOOLS.yaml`](.ai/TOOLS.yaml) — 12 chatbot tools catalog.  
→ [`.ai/SCHEMA.yaml`](.ai/SCHEMA.yaml) — Database schema (11 tables, 18 indexes).  
→ [`.ai/CHANGELOG.yaml`](.ai/CHANGELOG.yaml) — Version history v0.1→v0.4.  
→ [`CONVENTIONS.md`](CONVENTIONS.md) — DO/Never rules for code modifications.

## For Humans

→ [`USER_GUIDE.md`](USER_GUIDE.md) — Guida rapida in italiano per l'utente finale.

## Key Features
- 9-step job costing (materiali → prezzo finale)
- EBITDA, break-even, scenario planning, make-or-buy
- AI Chatbot CFO (DeepSeek, 12 tools, inline charts)
- Budget Annuale with Budget vs Actual
- Payment cycle analysis (DSO/DPO/CCC)
- 18 database indexes, WAL mode, zero N+1 queries

**v0.4.0** — May 2026.  
Security: binds localhost, password protection, prompt injection guard, html.escape on dynamic data.
