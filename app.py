import streamlit as st
import time
from agents import (
    build_reader_agent,
    build_search_agent,
    writer_chain,
    critic_chain,
)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ResearchMind · AI Research Agent",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: #e8e4dc;
}

.stApp {
    background: #0a0a0f;
    background-image:
        radial-gradient(ellipse 80% 50% at 20% -10%, rgba(255,140,50,0.12) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 80% 110%, rgba(255,80,30,0.08) 0%, transparent 55%);
}

#MainMenu, footer, header { visibility: hidden; }

.block-container {
    padding: 2rem 3rem 4rem;
    max-width: 1200px;
}

.hero {
    text-align: center;
    padding: 3.5rem 0 2.5rem;
}

.hero-eyebrow {
    font-family: 'DM Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 0.25em;
    text-transform: uppercase;
    color: #ff8c32;
    margin-bottom: 1rem;
}

.hero h1 {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2.8rem, 6vw, 5rem);
    font-weight: 800;
    color: #f0ebe0;
    margin-bottom: 1rem;
}

.hero h1 span {
    color: #ff8c32;
}

.hero-sub {
    font-size: 1rem;
    color: #a09890;
    max-width: 520px;
    margin: auto;
    line-height: 1.7;
}

.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(255,140,50,0.3), transparent);
    margin: 2rem 0;
}

.input-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,140,50,0.15);
    border-radius: 16px;
    padding: 2rem;
}

.stTextInput > div > div > input {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,140,50,0.25) !important;
    border-radius: 10px !important;
    color: #f0ebe0 !important;
}

.stButton > button {
    background: linear-gradient(135deg, #ff8c32 0%, #ff5a1a 100%) !important;
    color: #0a0a0f !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: bold !important;
    width: 100%;
}

.step-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px;
    padding: 1.2rem;
    margin-bottom: 1rem;
}

.step-card.active {
    border-color: rgba(255,140,50,0.5);
}

.step-card.done {
    border-color: rgba(80,200,120,0.5);
}

.step-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    color: #f0ebe0;
}

.status-running {
    color: #ff8c32;
}

.status-done {
    color: #50c878;
}

.status-waiting {
    color: #666;
}

.report-panel,
.feedback-panel {
    background: rgba(255,255,255,0.03);
    border-radius: 16px;
    padding: 2rem;
    margin-top: 1.5rem;
}

.report-panel {
    border: 1px solid rgba(255,140,50,0.2);
}

.feedback-panel {
    border: 1px solid rgba(80,200,120,0.2);
}

.section-heading {
    font-family: 'Syne', sans-serif;
    font-size: 1.3rem;
    font-weight: 700;
    margin: 2rem 0 1rem;
    color: #f0ebe0;
}

.notice {
    text-align: center;
    margin-top: 3rem;
    color: #666;
    font-size: 0.75rem;
}
</style>
""", unsafe_allow_html=True)

# ── Session State ────────────────────────────────────────────────────────────
for key in ("results", "running", "done", "current_step"):
    if key not in st.session_state:
        if key == "results":
            st.session_state[key] = {}
        elif key == "current_step":
            st.session_state[key] = 0
        else:
            st.session_state[key] = False

# ── Step Status ──────────────────────────────────────────────────────────────
def get_step_state(step_name):
    step_map = {
        "search": 1,
        "reader": 2,
        "writer": 3,
        "critic": 4
    }

    current = st.session_state.current_step

    if current > step_map[step_name]:
        return "done"

    elif current == step_map[step_name]:
        return "running"

    return "waiting"

# ── Step Card ────────────────────────────────────────────────────────────────
def step_card(title, state):

    state_label = {
        "waiting": ("WAITING", "status-waiting"),
        "running": ("RUNNING", "status-running"),
        "done": ("DONE", "status-done")
    }

    label, cls = state_label[state]

    card_class = ""
    if state == "running":
        card_class = "active"
    elif state == "done":
        card_class = "done"

    st.markdown(f"""
    <div class="step-card {card_class}">
        <div class="step-title">{title}</div>
        <div class="{cls}">{label}</div>
    </div>
    """, unsafe_allow_html=True)

# ── Hero ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div class="hero-eyebrow">Multi-Agent AI System</div>
    <h1>Research<span>Mind</span></h1>
    <p class="hero-sub">
        AI agents collaborate to search, scrape, write and critique detailed research reports.
    </p>
</div>

<div class="divider"></div>
""", unsafe_allow_html=True)

# ── Layout ───────────────────────────────────────────────────────────────────
left, spacer, right = st.columns([5, 0.5, 4])

with left:

    st.markdown('<div class="input-card">', unsafe_allow_html=True)

    topic = st.text_input(
        "Research Topic",
        placeholder="e.g. Future of AI agents"
    )

    run_btn = st.button("⚡ Run Research Pipeline")

    st.markdown('</div>', unsafe_allow_html=True)

with right:

    st.markdown('<div class="section-heading">Pipeline</div>', unsafe_allow_html=True)

    step_card("01 · Search Agent", get_step_state("search"))
    step_card("02 · Reader Agent", get_step_state("reader"))
    step_card("03 · Writer Chain", get_step_state("writer"))
    step_card("04 · Critic Chain", get_step_state("critic"))

# ── Run Button ───────────────────────────────────────────────────────────────
if run_btn:

    if not topic.strip():
        st.warning("Please enter a topic.")

    else:
        st.session_state.results = {}
        st.session_state.running = True
        st.session_state.done = False
        st.session_state.current_step = 1
        st.session_state.topic_input = topic

        st.rerun()

# ── Pipeline Execution ───────────────────────────────────────────────────────
if st.session_state.running and not st.session_state.done:

    results = st.session_state.results
    topic_val = st.session_state.topic_input

    # STEP 1
    if st.session_state.current_step == 1:

        with st.spinner("🔍 Search Agent is working..."):

            search_agent = build_search_agent()

            sr = search_agent.invoke({
                "messages": [
                    ("user",
                     f"Find recent and reliable information about: {topic_val}")
                ]
            })

            results["search"] = sr["messages"][-1].content

            st.session_state.results = results
            st.session_state.current_step = 2

            st.rerun()

    # STEP 2
    elif st.session_state.current_step == 2:

        with st.spinner("📄 Reader Agent is scraping content..."):

            reader_agent = build_reader_agent()

            rr = reader_agent.invoke({
                "messages": [(
                    "user",
                    f"""
                    Based on the search results below,
                    choose the best URL and scrape it deeply.

                    Search Results:
                    {results['search'][:1000]}
                    """
                )]
            })

            results["reader"] = rr["messages"][-1].content

            st.session_state.results = results
            st.session_state.current_step = 3

            st.rerun()

    # STEP 3
    elif st.session_state.current_step == 3:

        with st.spinner("✍️ Writer is drafting report..."):

            research = f"""
SEARCH RESULTS:
{results['search']}

SCRAPED CONTENT:
{results['reader']}
"""

            report = writer_chain.invoke({
                "topic": topic_val,
                "research": research
            })

            results["writer"] = report

            st.session_state.results = results
            st.session_state.current_step = 4

            st.rerun()

    # STEP 4
    elif st.session_state.current_step == 4:

        with st.spinner("🧐 Critic is reviewing report..."):

            feedback = critic_chain.invoke({
                "report": results["writer"]
            })

            results["critic"] = feedback

            st.session_state.results = results

            st.session_state.running = False
            st.session_state.done = True
            st.session_state.current_step = 5

            st.rerun()

# ── Results ──────────────────────────────────────────────────────────────────
r = st.session_state.results

if r:

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="section-heading">Results</div>',
        unsafe_allow_html=True
    )

    if "writer" in r:

        st.markdown("""
        <div class="report-panel">
        """, unsafe_allow_html=True)

        st.markdown(r["writer"])

        st.markdown("</div>", unsafe_allow_html=True)

        st.download_button(
            label="⬇ Download Report",
            data=r["writer"],
            file_name=f"research_report_{int(time.time())}.md",
            mime="text/markdown",
        )

    if "critic" in r:

        st.markdown("""
        <div class="feedback-panel">
        """, unsafe_allow_html=True)

        st.markdown(r["critic"])

        st.markdown("</div>", unsafe_allow_html=True)

# ── Footer ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="notice">
    ResearchMind · Multi-Agent Research Pipeline · Streamlit + LangChain
</div>
""", unsafe_allow_html=True)