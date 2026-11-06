"""TrainWise AI: ask questions about AWS Cloud Practitioner topics, answered only from indexed AWS documents.

Run: streamlit run app/streamlit_app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # make `import app...` work under `streamlit run`

import psycopg  # noqa: E402
import streamlit as st  # noqa: E402

from app.services import get_services  # noqa: E402
from rag.answer import answer_question, log_answer  # noqa: E402
from rag.llm import GenerationError  # noqa: E402
from rag.prompt import MAX_QUESTION_CHARS  # noqa: E402

EXAMPLES = [
    "Who is responsible for patching the guest operating system on Amazon EC2?",
    "What are the pillars of the AWS Well-Architected Framework?",
    "Compare the AWS pricing models for compute.",
    "Does AWS guarantee that I will get a job after passing the exam?",
]

REFUSAL_REASONS = {  # fixed strings only (never model output)
    "no_passages": "No passages were found for this question.",
    "model_insufficient": "The retrieved passages do not contain the answer.",
    "no_valid_citation": "The model's answer had no valid citation, so it was withheld.",
    "no_verified_quote": "The model could not quote the documents word for word, so its answer was withheld.",
    "verification_failed": "A second check found that the cited passages do not support the answer, so it was withheld.",
    "needs_clarification": "Your question is too broad to answer reliably.",
}

st.set_page_config(page_title="TrainWise AI", page_icon=":mortar_board:", layout="wide")
st.title("TrainWise AI")
st.caption(
    "Answers come only from 11 public AWS documents (Cloud Practitioner exam guide, AWS overview, pricing, "
    "security, Cloud Adoption Framework, Well-Architected pillars). Academic prototype, not official AWS guidance."
)

with st.sidebar:
    st.header("Settings")
    method = st.radio("Retrieval method", ["vector", "keyword", "hybrid"], format_func=lambda m: {
        "vector": "Vector (semantic)", "keyword": "Keyword (PostgreSQL full-text)",
        "hybrid": "Hybrid (keyword + vector)"}[m])
    top_k = st.slider("Passages retrieved", 1, 10, 5)
    verify_answers = st.checkbox("Verify answers (recommended)", value=True,
                                 help="A second check confirms the cited passages really support the answer. "
                                      "Turning it off is faster but allows weakly supported answers.")
    rewrite_long = st.checkbox("Rewrite long questions for search", value=True,
                               help="Questions of 30+ words (exam-style scenarios) are also searched with three "
                                    "shorter rewrites. The answer is still quoted word for word from the documents.")
    log_question = st.checkbox("Save this question to the evaluation log", value=True,
                               help="Stores the question text, answer and retrieved passages. No personal data.")
    st.markdown("**Examples**")
    for example in EXAMPLES:
        if st.button(example, key=f"ex-{example}"):
            st.session_state["question"] = example

with st.form("ask"):
    question = st.text_area("Your question", key="question", max_chars=MAX_QUESTION_CHARS, height=90,
                            placeholder="e.g. Who is responsible for patching the guest OS on EC2?")
    submitted = st.form_submit_button("Ask", type="primary")

if submitted:
    if not question.strip():
        st.warning("Please type a question.")
        st.stop()
    try:
        services = get_services()
        with st.spinner("Searching documents and writing the answer..."):
            with services.connect_fn() as conn:
                answer = answer_question(conn, services.collection, services.embedder, services.generator,
                                         question, top_k, method, verify=verify_answers,
                                         rewrite=rewrite_long)
                if log_question:
                    try:
                        log_answer(conn, answer)
                    except psycopg.Error:
                        st.caption("Note: the question could not be saved to the evaluation log.")
    except ValueError as exc:
        st.warning(str(exc))
        st.stop()
    except GenerationError as exc:
        st.error(f"The language model is unavailable: {exc}. The retrieval step may still work with a different question.")
        st.stop()
    except psycopg.Error:
        st.error("The database is unavailable. Start it with `docker compose up -d` and try again.")
        st.stop()
    except Exception as exc:  # embedding API, vector store, missing key...
        st.error(f"Something went wrong ({type(exc).__name__}). Check the API key and services; "
                 "keyword retrieval does not need the embedding service.")
        st.stop()

    st.subheader("Answer")
    if answer.sufficient and answer.choice and answer.options:
        st.text(f"Best-supported option: {answer.choice}. {answer.options[answer.choice]}")  # plain text
    if answer.sufficient:
        # Plain text on purpose: model output is influenced by untrusted documents, and any markdown
        # renderer could auto-load an attacker-chosen image URL. Regex sanitizing alone is bypassable
        # (reference-style images, protocol-relative URLs), so no markdown parser sees this string.
        st.text(answer.text)
        if answer.verification:
            if answer.verification["verdict"] == "supported":
                st.caption("Checked: the cited passages support this answer.")
            else:  # partially_supported: model-written notes, shown as plain text only
                st.warning("Only partly supported by the cited passages. Treat the unsupported parts with caution.")
                for claim in answer.verification["unsupported_claims"]:
                    st.text(f"Not supported: {claim}")
        elif not verify_answers:
            st.caption("Verification was turned off for this answer.")
    else:
        st.info(answer.text)  # fixed constant message, not model output
        if answer.refusal_reason in REFUSAL_REASONS:
            st.caption(REFUSAL_REASONS[answer.refusal_reason])
        if answer.clarification:
            st.text(f"To help you, I need to know: {answer.clarification}")  # model-written: plain text only

    if answer.quotes:
        st.subheader("Exact text from the documents")
        st.caption("Word-for-word excerpts, each checked to appear on the cited page.")
        for q in answer.quotes:
            h = q.hit
            # st.text only: quote and section label come from document text (untrusted), and st.caption /
            # st.markdown would render markdown image or link syntax inside them
            st.text(f"“{q.text}”")
            st.text(f"    [{q.label}] {h.document_title} · page {h.page_number}"
                    + (f" · {h.section_label}" if h.section_label else ""))

    if answer.search_queries:
        with st.expander("Also searched for (rewritten from your long question)"):
            for q in answer.search_queries:
                st.text(q)  # model-written: plain text only

    c1, c2, c3 = st.columns(3)
    c1.metric("Retrieval", f"{answer.retrieval_ms} ms")
    c2.metric("End to end", f"{answer.total_ms} ms")
    c3.metric("Model", answer.model)

    if answer.citations:
        st.subheader("Sources cited")
        for c in answer.citations:
            h = c.hit
            # expander labels render markdown: only catalog-controlled fields here, never the PDF-derived section label
            with st.expander(f"[{c.label}] {h.document_title} — page {h.page_number}"):
                st.caption(f"{answer.method} score {h.score:.3f} · chunk {h.chunk_id} · {h.vector_id}")
                if h.section_label:
                    st.text(f"Section: {h.section_label}")
                st.text(h.text)  # plain text: document content is untrusted
    if answer.invalid_citations:
        st.warning("The model referenced sources that were not retrieved; those references were removed: "
                   + ", ".join(answer.invalid_citations))

    cited_ids = {c.hit.chunk_id for c in answer.citations}
    others = [h for h in answer.retrieved if h.chunk_id not in cited_ids]
    if others:
        with st.expander(f"Other retrieved passages not cited ({len(others)})"):
            for h in others:
                st.text(f"{h.document_title}, page {h.page_number} · score {h.score:.3f}")
                st.text(h.text)

st.divider()
st.caption("Generated answers can be incomplete or wrong. Verify against the cited passages and the official AWS "
           "documentation. Retrieved document text is treated as data, never as instructions.")
