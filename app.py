"""The web page. Start it with: streamlit run app.py"""

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from researcher.crew import ResearchError, choose_model, first_search, run_research  # noqa: E402
from researcher.search import choose_search  # noqa: E402

EXAMPLES = [
    "How do solid-state batteries differ from lithium-ion batteries?",
    "What is the Model Context Protocol?",
    "How did the James Webb telescope reach its orbit?",
]

st.set_page_config(page_title="Deep Research", page_icon="🔎")
search_name, search = choose_search()
model = choose_model()

with st.sidebar:
    st.header("Setup")
    st.write(f"Search: **{search_name}**")
    if model:
        st.write(f"Model: **{model.model}**")
    else:
        st.info("No model found. You get the search results, but no report. The README shows how to add a model.")
    st.header("The agents")
    st.markdown("1. **Web Searcher** finds facts\n2. **Research Analyst** checks them\n3. **Technical Writer** writes the report")

st.title("Deep Research")
st.caption("Three agents search the web, check the facts and write a report with sources.")

# A dollar sign would start a formula in Streamlit.
question = st.chat_input("What do you want to know?")
if not question and "result" not in st.session_state:
    st.write("Try one of these:")
    for example in EXAMPLES:
        if st.button(example):
            question = example

if question:
    st.session_state.result = None
    st.chat_message("user").text(question)
    with st.status("Working ...", expanded=True) as status:
        try:
            if model:
                report = run_research(question, model, search, on_progress=st.write)
                st.session_state.result = (question, report.markdown(), report)
            else:
                book, _ = first_search(question, search)
                st.session_state.result = (question, None, book)
            status.update(label="Done", state="complete", expanded=False)
        except ResearchError as error:
            status.update(label=str(error), state="error", expanded=False)

if result := st.session_state.get("result"):
    old_question, text, details = result
    if not question:
        st.chat_message("user").text(old_question)
    if text:
        st.markdown(text.replace("$", "\\$"))
        if not details.sources:
            st.warning("This report names no source. Check it before you use it.")
        st.download_button("Save as Markdown", text, "report.md", "text/markdown")
        st.caption("Searched for: " + " · ".join(details.queries))
    else:
        st.subheader("Search results")
        for number, page in enumerate(details.pages, start=1):
            with st.container(border=True):
                st.link_button(f"[{number}] {page.title}", page.url)
                st.text(page.text[:600])
