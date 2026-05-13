# CONVENTIONS.md — Agent Rules for MVP-CFO

> Load before editing ANY file. These rules prevent the most common bugs.

## DO

- **DO** use `with get_session() as s:` for DB reads
- **DO** use `selectinload()` for eager loading relationships in list queries
- **DO** use `@st.cache_data(ttl=...)` on all DB query wrappers (return dicts, not ORM objects)
- **DO** clear cache with `.clear()` after every create/update/delete
- **DO** prefix ALL widget keys with page name: `dashboard_mese`, `anagr_cliente_nome`, `comm_codice`
- **DO** return dict from `@st.cache_data` functions — ORM objects are not serializable
- **DO** use `st.container(border=True)` for visual grouping
- **DO** put ALL custom CSS in `style.py` — no inline `<style>` tags in pages
- **DO** write code in English, UI labels in Italian
- **DO** call `inject_css()` at the top of every page's `main()`
- **DO** use `st.radio` with `if/elif` for tab lazy-loading (never `st.tabs` for heavy content)
- **DO** import ALL models and services at module level (top of file)

## NEVER

- **NEVER** `import` inside a function body — causes `UnboundLocalError` if the name is used earlier
- **NEVER** use raw SQL strings — 100% SQLAlchemy ORM only
- **NEVER** cache a SQLAlchemy session — cache the query result as a plain dict
- **NEVER** call `st.rerun()` inside a loop or without a condition
- **NEVER** use the same widget `key=` across different pages
- **NEVER** put expensive computation at module level (runs on every import)
- **NEVER** use `unsafe_allow_html=True` with user-supplied data without `html.escape()`
- **NEVER** return SQLAlchemy ORM objects from `@st.cache_data` decorated functions
- **NEVER** nest `st.columns` deeper than 2 levels
- **NEVER** use `st.tabs` for content that does DB queries — use `st.radio` with `if/elif`

## Caching TTL Reference

| Data type | TTL | Reason |
|-----------|-----|--------|
| Master data (clienti, fornitori, materiali, macchinari, risorse) | 3600s (1h) | Changes rarely |
| Dashboard KPIs | 300s (5min) | Changes with new commesse |
| Budget data | 600s (10min) | Changes during planning sessions |
| Fixed costs | 600s (10min) | Changes rarely |
| Commesse list | 300s (5min) | Changes with operations |
| Chatbot responses | 0 (never) | Must be always fresh |

## Session Pattern
```python
# ✅ READ (cached)
@st.cache_data(ttl=300, show_spinner=False)
def _cached_query(anno: int, mese: int) -> dict:
    with get_session() as s:
        return [{"id": x.id, ...} for x in s.query(Model).all()]

# ✅ WRITE (not cached)
with get_session() as s:
    s.add(Model(...))
    s.commit()
_cached_query.clear()  # invalidate
st.rerun()
```

## Widget Key Convention
```python
# ✅ Page-scoped keys
key="dashboard_mese"     # 01_dashboard.py
key="anagr_cliente_nome" # 02_anagrafiche.py
key="comm_codice"        # 04_commesse.py
key="budget_anno"        # 07_budget.py
key="chatbot_input"      # 08_chatbot.py

# ❌ Generic keys that collide across pages
key="nome"   # DON'T
key="data"   # DON'T
key="anno"   # DON'T
```

## Architecture Quick Reference
→ Full details: [.ai/MANIFEST.yaml](.ai/MANIFEST.yaml)  
→ Schema: [.ai/SCHEMA.yaml](.ai/SCHEMA.yaml)  
→ Tools: [.ai/TOOLS.yaml](.ai/TOOLS.yaml)
