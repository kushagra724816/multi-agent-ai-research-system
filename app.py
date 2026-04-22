"""
app.py — JARVIS · AI Research System
Upgraded Streamlit frontend with:
  • Horizontal animated pipeline flow
  • Live step status with glowing animations
  • Sources panel with clickable links
  • Copy / Download PDF / Save history
  • Dark / Light theme toggle
  • Session memory (persists across restarts)
"""

import time, json, io
from pathlib import Path

import streamlit as st
from fpdf import FPDF

from pipeline import run_research_pipeline
from rag import load_session_memory

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="JARVIS · AI Research System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Theme toggle (stored in session) ─────────────────────────────────────────
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

is_dark = st.session_state.theme == "dark"

BG          = "#0a0a0f"   if is_dark else "#f4f4f0"
SURFACE     = "rgba(255,255,255,0.03)" if is_dark else "rgba(0,0,0,0.04)"
SURFACE2    = "rgba(255,255,255,0.06)" if is_dark else "rgba(0,0,0,0.07)"
TEXT        = "#e8e4dc"   if is_dark else "#1a1a1a"
TEXT_MUTED  = "#706860"   if is_dark else "#888"
BORDER      = "rgba(255,255,255,0.08)" if is_dark else "rgba(0,0,0,0.1)"
ACCENT      = "#e6eb8d"
ACCENT2     = "#ff8c32"
GREEN       = "#50c878"
GRAD_BG     = (
    "radial-gradient(ellipse 80% 50% at 20% -10%, rgba(230,235,141,0.07) 0%, transparent 60%),"
    "radial-gradient(ellipse 60% 40% at 80% 110%, rgba(255,140,50,0.05) 0%, transparent 55%)"
    if is_dark else
    "radial-gradient(ellipse 80% 50% at 20% -10%, rgba(230,235,141,0.12) 0%, transparent 60%),"
    "radial-gradient(ellipse 60% 40% at 80% 110%, rgba(255,140,50,0.08) 0%, transparent 55%)"
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700;800;900&family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

html, body, [class*="css"] {{
    font-family: 'DM Sans', sans-serif;
    color: {TEXT};
}}
.stApp {{
    background: {BG};
    background-image: {GRAD_BG};
    transition: background 0.4s;
}}
#MainMenu, footer, header {{ visibility: hidden; }}
.block-container {{ padding: 2rem 3rem 4rem; max-width: 1300px; }}

/* ── HERO ── */
.hero {{
    text-align: center;
    padding: 3rem 0 1.5rem;
}}
.hero-eyebrow {{
    font-family: 'DM Mono', monospace;
    font-size: 0.7rem;
    font-weight: 500;
    letter-spacing: 0.28em;
    text-transform: uppercase;
    color: {ACCENT2};
    margin-bottom: 0.8rem;
    opacity: 0.9;
}}
.hero h1 {{
    font-family: 'Orbitron', sans-serif;
    font-size: clamp(3rem, 8vw, 6.5rem);
    font-weight: 900;
    line-height: 1;
    letter-spacing: 0.12em;
    margin: 0 0 0.6rem;
    background: linear-gradient(135deg, {ACCENT} 0%, #f5f7c0 40%, #c8cc6a 75%, {ACCENT} 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    filter: drop-shadow(0 0 18px rgba(230,235,141,0.5)) drop-shadow(0 0 45px rgba(230,235,141,0.2));
    text-transform: uppercase;
}}
.hero-sub {{
    font-size: 1rem;
    font-weight: 300;
    color: {TEXT_MUTED};
    max-width: 500px;
    margin: 0 auto;
    line-height: 1.7;
}}
.divider {{
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(230,235,141,0.25), transparent);
    margin: 1.5rem 0;
}}

/* ── INPUT AREA ── */
.stTextInput > div > div > input {{
    background: rgba(10,10,15,0.6) !important;
    border: 1.5px solid rgba(230,235,141,0.3) !important;
    border-radius: 14px !important;
    color: {TEXT} !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 1.15rem !important;
    padding: 1.2rem 1.5rem !important;
    transition: all 0.25s !important;
    box-shadow: 0 2px 16px rgba(0,0,0,0.2), inset 0 1px 0 rgba(255,255,255,0.04) !important;
    caret-color: {ACCENT} !important;
}}
.stTextInput > div > div > input::placeholder {{
    color: rgba(160,152,144,0.45) !important;
    font-style: italic !important;
}}
.stTextInput > div > div > input:focus {{
    border-color: {ACCENT} !important;
    box-shadow: 0 0 0 4px rgba(230,235,141,0.12), 0 2px 20px rgba(230,235,141,0.06) !important;
    outline: none !important;
}}
.stTextInput > label {{
    font-family: 'DM Mono', monospace !important;
    font-size: 0.75rem !important;
    letter-spacing: 0.18em !important;
    text-transform: uppercase !important;
    color: {ACCENT} !important;
    font-weight: 500 !important;
    opacity: 0.85 !important;
}}

/* ── BUTTONS ── */
.stButton > button {{
    background: linear-gradient(135deg, {ACCENT} 0%, #c8cc6a 100%) !important;
    color: #0a0a0f !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.05em !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.65rem 2rem !important;
    cursor: pointer !important;
    transition: transform 0.15s, box-shadow 0.15s !important;
    box-shadow: 0 4px 20px rgba(230,235,141,0.25) !important;
    width: 100%;
}}
.stButton > button:hover {{
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 28px rgba(230,235,141,0.35) !important;
}}

/* ── PIPELINE FLOW (horizontal) ── */
.pipeline-flow {{
    display: flex;
    align-items: center;
    gap: 0;
    margin: 1.5rem 0;
    overflow-x: auto;
    padding-bottom: 0.5rem;
}}
.pipeline-step {{
    flex: 1;
    min-width: 130px;
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 12px;
    padding: 1rem 0.8rem;
    text-align: center;
    position: relative;
    transition: all 0.4s ease;
}}
.pipeline-step.active {{
    border-color: {ACCENT};
    background: rgba(230,235,141,0.06);
    box-shadow: 0 0 20px rgba(230,235,141,0.15), 0 0 40px rgba(230,235,141,0.06);
    animation: pulse-glow 1.6s ease-in-out infinite;
}}
.pipeline-step.done {{
    border-color: {GREEN};
    background: rgba(80,200,120,0.05);
}}
@keyframes pulse-glow {{
    0%, 100% {{ box-shadow: 0 0 15px rgba(230,235,141,0.2); }}
    50%        {{ box-shadow: 0 0 35px rgba(230,235,141,0.35), 0 0 60px rgba(230,235,141,0.1); }}
}}
.pipeline-arrow {{
    width: 32px;
    flex-shrink: 0;
    text-align: center;
    font-size: 1.2rem;
    color: {TEXT_MUTED};
    margin: 0 -4px;
}}
.step-icon {{ font-size: 1.5rem; margin-bottom: 0.3rem; }}
.step-name {{
    font-family: 'Syne', sans-serif;
    font-size: 0.72rem;
    font-weight: 700;
    color: {TEXT};
    letter-spacing: 0.05em;
    text-transform: uppercase;
}}
.step-badge {{
    font-family: 'DM Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.12em;
    margin-top: 0.3rem;
    display: block;
}}
.badge-waiting {{ color: {TEXT_MUTED}; }}
.badge-running {{ color: {ACCENT}; animation: blink 1s step-end infinite; }}
.badge-done    {{ color: {GREEN}; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}

/* ── RESULT CARDS ── */
.result-card {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 14px;
    padding: 1.6rem 2rem;
    margin-bottom: 1.4rem;
    position: relative;
    overflow: hidden;
}}
.result-card::before {{
    content: '';
    position: absolute;
    left: 0; top: 0; bottom: 0;
    width: 3px;
    border-radius: 14px 0 0 14px;
}}
.result-card.report::before  {{ background: {ACCENT}; }}
.result-card.critic::before  {{ background: {GREEN}; }}
.result-card.sources::before {{ background: {ACCENT2}; }}
.card-label {{
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    font-weight: 500;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    margin-bottom: 1rem;
    padding-bottom: 0.6rem;
    border-bottom: 1px solid {BORDER};
}}
.card-label.accent  {{ color: {ACCENT}; }}
.card-label.green   {{ color: {GREEN}; }}
.card-label.orange  {{ color: {ACCENT2}; }}

/* ── SOURCES ── */
.source-item {{
    display: flex;
    align-items: center;
    gap: 0.6rem;
    padding: 0.5rem 0;
    border-bottom: 1px solid {BORDER};
    font-size: 0.82rem;
}}
.source-item:last-child {{ border-bottom: none; }}
.source-dot {{
    width: 6px; height: 6px;
    border-radius: 50%;
    background: {ACCENT2};
    flex-shrink: 0;
}}
.source-item a {{
    color: {ACCENT};
    text-decoration: none;
    word-break: break-all;
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
}}
.source-item a:hover {{ text-decoration: underline; }}

/* ── HISTORY ── */
.history-item {{
    background: {SURFACE2};
    border-radius: 10px;
    padding: 0.9rem 1.2rem;
    margin-bottom: 0.7rem;
    border: 1px solid {BORDER};
}}
.history-topic {{
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 0.88rem;
    color: {ACCENT};
    margin-bottom: 0.2rem;
}}
.history-ts {{
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    color: {TEXT_MUTED};
    letter-spacing: 0.08em;
}}

/* ── SHIMMER (loading placeholder) ── */
.shimmer {{
    background: linear-gradient(90deg, {SURFACE} 25%, {SURFACE2} 50%, {SURFACE} 75%);
    background-size: 200% 100%;
    animation: shimmer 1.4s infinite;
    border-radius: 8px;
    height: 14px;
    margin-bottom: 8px;
}}
@keyframes shimmer {{ 0%{{ background-position:200% 0 }} 100%{{ background-position:-200% 0 }} }}

/* ── MISC ── */
.section-heading {{
    font-family: 'Syne', sans-serif;
    font-size: 1.1rem;
    font-weight: 700;
    color: {TEXT};
    margin: 1.5rem 0 0.8rem;
}}
.notice {{
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    color: {TEXT_MUTED};
    text-align: center;
    margin-top: 3rem;
    letter-spacing: 0.08em;
}}
details summary {{
    font-family: 'DM Mono', monospace !important;
    font-size: 0.72rem !important;
    color: {TEXT_MUTED} !important;
    letter-spacing: 0.1em !important;
    cursor: pointer;
}}
</style>
""", unsafe_allow_html=True)


# ── Session state init ────────────────────────────────────────────────────────
defaults = {
    "results": {},
    "running": False,
    "done": False,
    "current_step": 0,
    "past_sessions": load_session_memory(),
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ── PDF generator ─────────────────────────────────────────────────────────────
def generate_pdf(topic: str, report: str, feedback: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "JARVIS Research Report", ln=True, align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Topic: {topic}", ln=True, align="C")
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Research Report", ln=True)
    pdf.set_font("Helvetica", "", 10)
    for line in report.split("\n"):
        pdf.multi_cell(0, 6, line[:200])
    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Critic Feedback", ln=True)
    pdf.set_font("Helvetica", "", 10)
    for line in feedback.split("\n"):
        pdf.multi_cell(0, 6, line[:200])
    return bytes(pdf.output())


# ── Pipeline step renderer ────────────────────────────────────────────────────
STEPS = [
    ("🔍", "Search",  "Searching web"),
    ("🌐", "Loader",  "Loading URLs"),
    ("🧠", "RAG",     "Embedding docs"),
    ("✍️", "Writer",  "Drafting report"),
    ("🧐", "Critic",  "Reviewing"),
]

def render_pipeline(current: int, done_steps: set):
    html = '<div class="pipeline-flow">'
    for i, (icon, name, desc) in enumerate(STEPS):
        if i in done_steps:
            cls, badge_cls, label = "done", "badge-done", "✓ DONE"
        elif i == current and st.session_state.running:
            cls, badge_cls, label = "active", "badge-running", "● LIVE"
        else:
            cls, badge_cls, label = "", "badge-waiting", "WAITING"
        html += f"""
        <div class="pipeline-step {cls}">
            <div class="step-icon">{icon}</div>
            <div class="step-name">{name}</div>
            <span class="step-badge {badge_cls}">{label}</span>
        </div>"""
        if i < len(STEPS) - 1:
            html += '<div class="pipeline-arrow">›</div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


# ── HERO ──────────────────────────────────────────────────────────────────────
col_theme = st.columns([9, 1])[1]
with col_theme:
    theme_label = "☀️" if is_dark else "🌙"
    if st.button(theme_label, key="theme_btn"):
        st.session_state.theme = "light" if is_dark else "dark"
        st.rerun()

st.markdown(f"""
<div class="hero">
    <div class="hero-eyebrow">Multi-Agent · RAG · Pinecone · WebBaseLoader</div>
    <h1>JARVIS</h1>
    <div class="hero-sub">A production-grade AI research system. Enter a topic — get a structured, sourced, AI-reviewed report.</div>
</div>
<div class="divider"></div>
""", unsafe_allow_html=True)


# ── LAYOUT ────────────────────────────────────────────────────────────────────
col_left, col_gap, col_right = st.columns([5, 0.4, 4])

with col_left:
    topic = st.text_input(
        "Research Topic",
        placeholder="e.g. Quantum computing breakthroughs in 2025",
        key="topic_input",
    )

    run_btn = st.button("⚡  Run Research Pipeline", use_container_width=True)

    # Example chips
    st.markdown("""
    <div style="display:flex;gap:0.4rem;flex-wrap:wrap;margin:0.8rem 0 1.2rem;">
        <span style="font-family:'DM Mono',monospace;font-size:0.65rem;color:#605850;letter-spacing:0.1em;align-self:center;">TRY →</span>
    """, unsafe_allow_html=True)
    for ex in ["LLM agents 2025", "CRISPR gene editing", "Fusion energy", "Climate policy 2025"]:
        st.markdown(f"""
        <span style="background:rgba(230,235,141,0.06);border:1px solid rgba(230,235,141,0.12);
            border-radius:6px;padding:0.22rem 0.65rem;font-size:0.72rem;color:#a09890;
            font-family:'DM Sans',sans-serif;cursor:default;">{ex}</span>
        """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # ── Past Sessions History ──
    if st.session_state.past_sessions:
        st.markdown('<div class="section-heading">📚 Session History</div>', unsafe_allow_html=True)
        for s in reversed(st.session_state.past_sessions[-5:]):
            st.markdown(f"""
            <div class="history-item">
                <div class="history-topic">📄 {s['topic']}</div>
                <div class="history-ts">🕐 {s['timestamp']} · {len(s.get('sources',[]))} sources</div>
            </div>
            """, unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="section-heading">Pipeline Flow</div>', unsafe_allow_html=True)
    r = st.session_state.results
    done_set: set[int] = set()
    if r:
        step_keys = ["search", "reader", "rag", "writer", "critic"]
        for idx, k in enumerate(step_keys):
            if k in r:
                done_set.add(idx)

    render_pipeline(st.session_state.current_step, done_set)

    # Sources panel (shown while or after running)
    if r.get("sources"):
        st.markdown('<div class="result-card sources"><div class="card-label orange">🔗 Sources Used</div>', unsafe_allow_html=True)
        sources_html = ""
        for i, url in enumerate(r["sources"]):
            marker = "🥇" if i == 0 else "·"
            sources_html += f'<div class="source-item"><span class="source-dot"></span><a href="{url}" target="_blank">{url[:70]}{"…" if len(url)>70 else ""}</a></div>'
        st.markdown(sources_html + "</div>", unsafe_allow_html=True)


# ── RUN PIPELINE ──────────────────────────────────────────────────────────────
if run_btn:
    if not topic.strip():
        st.warning("Please enter a research topic first.")
    else:
        st.session_state.results = {}
        st.session_state.running = True
        st.session_state.done = False
        st.session_state.current_step = 0
        st.rerun()

if st.session_state.running and not st.session_state.done:
    topic_val = st.session_state.topic_input
    results: dict = {}

    progress_placeholder = st.empty()

    step_labels = [
        "🔍 Search Agent is gathering information…",
        "🌐 Loading URLs with WebBaseLoader…",
        "🧠 Embedding into Pinecone (RAG)…",
        "✍️ Writer is drafting the report…",
        "🧐 Critic is scoring the report…",
    ]

    for step_i, label in enumerate(step_labels):
        st.session_state.current_step = step_i
        with progress_placeholder.container():
            st.info(label)

        if step_i == 0:
            # Check Vector Database for existing knowledge (but don't skip)
            from pinecone_store import PineconeRAGStore
            try:
                rag_store = PineconeRAGStore()
                context, found = rag_store.query_context(topic_val, top_k=3, threshold=0.85)
                if found:
                    results["rag_prior"] = context
                else:
                    results["rag_prior"] = ""
            except Exception as e:
                results["rag_prior"] = ""
            
            # Always perform fresh search
            from agents import build_search_agent
            agent = build_search_agent()
            out = agent.invoke({"messages": [("user", f"Find recent, reliable and detailed information about: {topic_val}")]})
            results["search"] = out["messages"][-1].content if "messages" in out else ""

        elif step_i == 1:
            # Reader / URL loader - Always run
            from tools import extract_urls_from_text
            from agents import build_reader_agent
            urls = extract_urls_from_text(results["search"], max_urls=3)
            results["urls"] = urls
            if urls:
                agent = build_reader_agent()
                out = agent.invoke({"messages": [("user", f"Load content from these URLs: {', '.join(urls)}\nTopic: {topic_val}")]})
                results["reader"] = out["messages"][-1].content if "messages" in out else ""
            else:
                results["reader"] = results["search"]

        elif step_i == 2:
            # RAG - Always store and retrieve
            from pinecone_store import PineconeRAGStore
            try:
                rag_store = PineconeRAGStore()
                if results.get("reader"):
                    rag_store.store_content(results["reader"], {"url": "reader-agent-extract", "title": topic_val})
                if results.get("search"):
                    rag_store.store_content(results["search"], {"url": "search", "title": topic_val})
                
                # Merge prior context with fresh context
                rag_ctx, _ = rag_store.query_context(topic_val, top_k=5)
                results["rag"] = rag_ctx
            except Exception as e:
                results["rag"] = results.get("reader", "")

        elif step_i == 3:
            # Writer
            from agents import writer_chain
            combined = f"SEARCH:\n{results['search']}\n\nSCRAPED:\n{results['reader']}"
            results["writer"] = writer_chain.invoke({
                "topic": topic_val,
                "rag_context": results.get("rag", ""),
                "research": combined,
            })

        elif step_i == 4:
            # Critic
            from agents import critic_chain
            results["critic"] = critic_chain.invoke({"report": results["writer"]})

        results["sources"] = results.get("urls", [])
            
        st.session_state.results = dict(results)

    # Save session memory
    from rag import save_session_memory, load_session_memory
    try:
        save_session_memory(
            topic=topic_val,
            report=results.get("writer", ""),
            feedback=results.get("critic", ""),
            sources=results.get("urls", []),
        )
        st.session_state.past_sessions = load_session_memory()
    except Exception:
        pass

    progress_placeholder.empty()
    st.session_state.running = False
    st.session_state.done = True
    st.rerun()


# ── RESULTS ───────────────────────────────────────────────────────────────────
r = st.session_state.results

if r:
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-heading">Results</div>', unsafe_allow_html=True)

    # Raw outputs (collapsed)
    if "search" in r:
        with st.expander("🔍 Search Results (raw)", expanded=False):
            st.text(r["search"][:2000])

    if "reader" in r:
        with st.expander("🌐 Loaded Page Content (raw)", expanded=False):
            st.text(r["reader"][:2000])

    if "rag" in r:
        with st.expander("🧠 RAG Context Retrieved", expanded=False):
            st.text(r["rag"][:2000])

    # ── REPORT ──
    if "writer" in r:
        st.markdown('<div class="result-card report"><div class="card-label accent">📝 Research Report</div>', unsafe_allow_html=True)
        st.markdown(r["writer"])
        st.markdown("</div>", unsafe_allow_html=True)

        # Action buttons
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        with btn_col1:
            st.download_button(
                "⬇️  Download .md",
                data=r["writer"],
                file_name=f"jarvis_report_{int(time.time())}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with btn_col2:
            try:
                pdf_bytes = generate_pdf(
                    st.session_state.topic_input,
                    r.get("writer", ""),
                    r.get("critic", ""),
                )
                st.download_button(
                    "📄  Download PDF",
                    data=pdf_bytes,
                    file_name=f"jarvis_report_{int(time.time())}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as e:
                st.caption(f"PDF unavailable: {e}")
        with btn_col3:
            st.download_button(
                "💾  Save as JSON",
                data=json.dumps({
                    "topic": st.session_state.topic_input,
                    "report": r.get("writer", ""),
                    "feedback": r.get("critic", ""),
                    "sources": r.get("sources", []),
                }, indent=2),
                file_name=f"jarvis_session_{int(time.time())}.json",
                mime="application/json",
                use_container_width=True,
            )

    # ── CRITIC ──
    if "critic" in r:
        st.markdown('<div class="result-card critic"><div class="card-label green">🧐 Critic Feedback</div>', unsafe_allow_html=True)
        st.markdown(r["critic"])
        st.markdown("</div>", unsafe_allow_html=True)


# ── FOOTER ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="notice">
    JARVIS · LangChain · LangGraph · Pinecone RAG · WebBaseLoader · Groq LLM · Streamlit
</div>
""", unsafe_allow_html=True)