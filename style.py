"""Design system CSS for MVP CFO — Industrial Manufacturing theme.

Inspired by the UI Designer skill: consistent tokens, card-based layout,
professional CFO cockpit feel for Italian CNC manufacturing SMEs.
"""

CUSTOM_CSS = """
<style>
/* =========================================================================
   Design Tokens — Industrial CFO Cockpit
   ========================================================================= */

:root {
    --navy-900: #0d1b2a;
    --navy-800: #1a2332;
    --navy-700: #243447;
    --steel-600: #2d3748;
    --steel-500: #4a5568;
    --steel-400: #718096;
    --steel-300: #a0aec0;
    --steel-200: #e2e8f0;
    --steel-100: #edf2f7;
    --steel-50: #f7f8fa;
    --orange-600: #d4740b;
    --orange-500: #f6851f;
    --orange-400: #f89e3b;
    --orange-100: #fef3e7;
    --teal-500: #10b981;
    --teal-100: #d1fae5;
    --red-500: #ef4444;
    --red-100: #fee2e2;
    --amber-500: #f59e0b;
    --amber-100: #fef3c7;
    --blue-500: #3b82f6;
    --blue-100: #dbeafe;
}

/* =========================================================================
   Global overrides
   ========================================================================= */

/* Main background */
.stApp {
    background: linear-gradient(135deg, #f0f2f6 0%, #e8ecf1 100%);
}

/* Sidebar — dark industrial */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d1b2a 0%, #1a2332 100%);
    border-right: 1px solid rgba(255,255,255,0.05);
}
[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: #f6851f !important;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.08);
}

/* Hide Streamlit default header/footer */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: transparent;
}

/* =========================================================================
   Typography
   ========================================================================= */

h1 {
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    color: #0d1b2a !important;
    letter-spacing: -0.02em;
    padding-bottom: 0.25rem;
    border-bottom: 3px solid #f6851f;
    display: inline-block;
    margin-bottom: 1.5rem;
}

h2 {
    font-size: 1.25rem !important;
    font-weight: 600 !important;
    color: #1a2332 !important;
}

h3 {
    font-size: 1.05rem !important;
    font-weight: 600 !important;
    color: #2d3748 !important;
}

/* =========================================================================
   Metric Cards — CFO cockpit style
   ========================================================================= */

[data-testid="stMetric"] {
    background: white;
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    border: 1px solid #e2e8f0;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.06);
    transition: box-shadow 0.2s ease, transform 0.2s ease;
}
[data-testid="stMetric"]:hover {
    box-shadow: 0 4px 12px rgba(0,0,0,0.08), 0 2px 4px rgba(0,0,0,0.04);
    transform: translateY(-1px);
}
[data-testid="stMetric"] label {
    font-size: 0.75rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #718096 !important;
}
[data-testid="stMetric"] [data-testid="stMetricValue"] {
    font-size: 1.75rem !important;
    font-weight: 700 !important;
    color: #0d1b2a !important;
}

/* =========================================================================
   Cards / Expanders
   ========================================================================= */

[data-testid="stExpander"] {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    margin-bottom: 0.75rem;
}
[data-testid="stExpander"] summary {
    font-weight: 600;
    color: #1a2332;
}

/* =========================================================================
   DataFrames / Tables
   ========================================================================= */

[data-testid="stDataFrame"] {
    border-radius: 10px;
    overflow: hidden;
    border: 1px solid #e2e8f0;
}
[data-testid="stDataFrame"] th {
    background: #f7f8fa !important;
    color: #2d3748 !important;
    font-weight: 600 !important;
    font-size: 0.8rem !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
[data-testid="stDataFrame"] td {
    font-size: 0.875rem;
    color: #2d3748;
}
[data-testid="stDataFrame"] tr:nth-child(even) td {
    background: #fafbfc;
}

/* =========================================================================
   Buttons
   ========================================================================= */

.stButton > button {
    border-radius: 8px;
    font-weight: 500;
    font-size: 0.875rem;
    transition: all 0.15s ease;
    border: 1px solid transparent;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

/* Primary button — orange */
.stButton > button[kind="primary"],
div:not([data-testid="stForm"]) > .stButton > button {
    background-color: #f6851f;
    color: white;
}
.stButton > button[kind="primary"]:hover {
    background-color: #d4740b;
}

/* Secondary / form buttons */
[data-testid="stForm"] .stButton > button {
    background-color: #f7f8fa;
    border: 1px solid #e2e8f0;
    color: #2d3748;
}
[data-testid="stForm"] .stButton > button:hover {
    background-color: #edf2f7;
    border-color: #a0aec0;
}

/* Delete confirm buttons */
button[kind="secondary"] {
    background-color: #fef2f2 !important;
    border-color: #fecaca !important;
    color: #dc2626 !important;
}

/* =========================================================================
   Forms
   ========================================================================= */

[data-testid="stForm"] {
    background: #fafbfc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1.25rem;
}
[data-testid="stForm"] label {
    font-weight: 500 !important;
    color: #2d3748 !important;
    font-size: 0.85rem !important;
}
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input {
    border-radius: 8px;
    border: 1px solid #e2e8f0;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus {
    border-color: #f6851f;
    box-shadow: 0 0 0 3px rgba(246,133,31,0.1);
}

/* =========================================================================
   Select boxes
   ========================================================================= */

[data-testid="stSelectbox"] > div {
    border-radius: 8px;
}

/* =========================================================================
   Tabs — industrial style
   ========================================================================= */

[data-testid="stTabs"] {
    background: transparent;
}
[data-testid="stTabs"] [role="tab"] {
    font-weight: 500;
    color: #718096;
    border-radius: 8px 8px 0 0;
    padding: 0.6rem 1.2rem;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    color: #f6851f;
    border-bottom: 3px solid #f6851f;
    background: white;
}

/* =========================================================================
   Info / Warning / Success boxes
   ========================================================================= */

[data-testid="stInfo"] {
    background: #f7f8fa;
    border-left: 4px solid #3b82f6;
    border-radius: 8px;
}
[data-testid="stSuccess"] {
    background: #d1fae5;
    border-left: 4px solid #10b981;
    border-radius: 8px;
}
[data-testid="stWarning"] {
    background: #fef3c7;
    border-left: 4px solid #f59e0b;
    border-radius: 8px;
}
[data-testid="stError"] {
    background: #fee2e2;
    border-left: 4px solid #ef4444;
    border-radius: 8px;
}

/* =========================================================================
   Plotly charts — card wrapper
   ========================================================================= */

.js-plotly-plot {
    border-radius: 12px;
    overflow: hidden;
}

/* =========================================================================
   Horizontal rule
   ========================================================================= */

hr {
    border-color: #e2e8f0;
    margin: 1.5rem 0;
}

/* =========================================================================
   Section containers — card grouping for metric rows
   ========================================================================= */

.section-card {
    background: white;
    border-radius: 12px;
    padding: 1rem 1.25rem;
    border: 1px solid #e2e8f0;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    margin-bottom: 1rem;
}

/* =========================================================================
   KPI row with label
   ========================================================================= */

.kpi-row-label {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #718096;
    margin-bottom: 0.5rem;
}

/* =========================================================================
   Chat message styling
   ========================================================================= */

[data-testid="stChatMessage"] {
    background: white;
    border-radius: 12px;
    padding: 0.75rem 1rem;
    border: 1px solid #e2e8f0;
    margin-bottom: 0.5rem;
}

/* =========================================================================
   Tooltip / Caption
   ========================================================================= */

.stCaption {
    color: #718096 !important;
    font-size: 0.8rem !important;
}

/* =========================================================================
   Number input — tighter
   ========================================================================= */

[data-testid="stNumberInput"] input {
    font-variant-numeric: tabular-nums;
}
</style>"""


def inject_css():
    """Inject the custom CSS into the current Streamlit page."""
    import streamlit as st
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
