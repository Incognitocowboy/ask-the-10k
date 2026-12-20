"""Web page for Ask the 10-K. Run with: uv run streamlit run app.py"""

import sys
from pathlib import Path

import streamlit as st

# Make the package importable on hosts that install requirements.txt
# without installing this project itself (e.g. Streamlit Community Cloud).
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ask10k import pipeline
from ask10k.config import COMPANIES
from ask10k.limits import HourlyLimit

MAX_QUESTIONS = 10  # per visit, so a public link can't run up the API bill
SITE_PER_HOUR = 60  # across all visitors, since the per-visit count resets on reload

EXAMPLES = [
    "How much did Nvidia spend on research and development in fiscal 2026?",
    "What were Apple's Greater China net sales in fiscal 2026?",
    "What risks does Microsoft describe related to AI regulation?",
]

st.set_page_config(page_title="Ask the 10-K", page_icon="📄")
st.title("Ask the 10-K")
st.write(
    "Ask about Apple, Microsoft and Nvidia's last three annual reports "
    "(fiscal 2024–2026). Answers come only from the filings, with sources."
)


@st.cache_resource(show_spinner="Loading the search index and models...")
def load():
    pipeline.warm_up()
    return True


@st.cache_resource
def site_limit():
    return HourlyLimit(SITE_PER_HOUR)  # one shared instance for every visitor


load()
st.session_state.setdefault("asked", 0)


def use_example(text):
    st.session_state.question = text
    st.session_state.submit = True


with st.expander("Try an example"):
    for i, example in enumerate(EXAMPLES):
        st.button(example, key=f"example-{i}", on_click=use_example, args=(example,))

question = st.text_input("Your question", key="question")
use_rerank = st.toggle("Re-rank search results", value=True,
                       help="Turn off to see how answers change with embedding search alone.")
clicked = st.button("Ask", key="ask", type="primary")
submitted = clicked or st.session_state.pop("submit", False)

if submitted and question.strip():
    if st.session_state.asked >= MAX_QUESTIONS:
        st.warning(f"You've reached the limit of {MAX_QUESTIONS} questions for this visit.")
    elif not site_limit().try_use():
        st.warning("The demo is busy right now (hourly question limit reached). "
                   "Please try again later.")
    else:
        with st.spinner("Searching the filings..."):
            result = pipeline.ask(question.strip(), use_rerank=use_rerank)
        if result.failed:
            site_limit().refund()  # nothing was answered, so don't count it
        else:
            st.session_state.asked += 1
        st.session_state.result = result

# Keep showing the last answer, so changing the toggle doesn't wipe it.
result = st.session_state.get("result")
if result:
    st.markdown(result.text)
    if result.sources:
        st.subheader("Sources")
    for n, chunk in enumerate(result.sources, 1):
        name = COMPANIES[chunk.company]["name"]
        with st.expander(f"[{n}] {name} FY{chunk.fiscal_year}, {chunk.item}. {chunk.title}"):
            st.markdown(f"[Open the filing on sec.gov]({chunk.url})")
            st.text(chunk.text.split("\n\n", 1)[-1])

st.caption(
    "Not investment advice. Built with embedding search, a cross-encoder re-ranker "
    "and Claude. Data: SEC EDGAR."
)
