"""RAG • document-only Streamlit interface."""
from html import escape
from time import perf_counter
import streamlit as st

st.set_page_config(page_title="RAG · Document Q&A", page_icon=":material/layers:", layout="wide")

from src.agents.rag_agent import RAGAgent
from src.interface import brand, section, style, welcome, footer
from src.providers import SERVICES, client, settings

style()
state = st.session_state
state.setdefault("history", [])
state.setdefault("files", [])
state.setdefault("version", 0)
state.setdefault("provider", "Gemini")
state.setdefault("agent", None)
state.setdefault("key_version", 0)

def reset():
    state.agent = None
    state.files = []
    state.history = []
    state.version += 1


def add_files(items):
    if not items:
        return
    if state.agent is None:
        # Indexing is local and does not require a generation key.
        state.agent = RAGAgent(llm=False)
    notes = []
    for name, data in items:
        try:
            chunks = state.agent.add_pdf_bytes(data, name)
            if chunks:
                state.files.append((name, chunks))
            else:
                notes.append("Duplicate PDF skipped.")
        except Exception:
            notes.append("Could not index a PDF. Check for readable text, size or password protection.")
    state.version += 1
    if notes:
        state.notice = " ".join(notes)
    st.rerun()


def plain(text):
    st.markdown(f'<div class="passage">{escape(text)}</div>', unsafe_allow_html=True)


def render(item):
    with st.chat_message("user", avatar=":material/person:"):
        plain(item["question"])
    with st.chat_message("assistant", avatar=":material/menu_book:"):
        st.caption("  ·  ".join([item["provider"], item["model"], item["timing"]]))
        st.markdown(item["answer"])
        sources = item["sources"]
        with st.expander(f"View sources  ·  {len(sources)} passages"):
            for n, source in enumerate(sources, 1):
                if n > 1:
                    st.divider()
                plain(f"Source {n}  /  {source['source_file']}  /  Page {source['page']}")
                plain(source["preview"])


def transcript():
    lines = []
    for item in state.history:
        lines.extend([item["question"], item["answer"], item["provider"] + " / " + item["model"]])
        for n, source in enumerate(item["sources"], 1):
            lines.append(f"[Source {n}] {source['source_file']} p. {source['page']}\n{source['preview']}")
    return "\n\n".join(lines)


with st.container(key="topbar"):
    left, right = st.columns([3, 1], vertical_alignment="center")
    with left:
        brand()
    with right:
        with st.popover(state.provider, icon=":material/tune:", use_container_width=True):
            st.selectbox("AI provider", list(SERVICES), key="provider")
            provider = state.provider
            default, server_key = settings(provider)
            if provider == "Custom":
                st.caption("Operator-configured endpoint. Only the Space owner can set its credentials.")
            personal = False
            if provider != "Custom":
                personal = not server_key or st.toggle("Use my own API key", key="own_" + provider)
            if personal:
                st.caption("Your key passes through this Space to the selected provider. Only use a restricted test key on a trusted deployment.")
                model = st.text_input("Model ID", default, key="model_" + provider, max_chars=120).strip()
                token = st.text_input("API key", type="password", key=f"key_{provider}_{state.key_version}").strip()
                if st.button("Forget key"):
                    state.key_version += 1
                    if state.agent is not None:
                        state.agent.cache.clear()
                    st.rerun()
            else:
                model, token = default, server_key
                st.caption("Space model · " + model)
            st.caption("Questions and retrieved passages go to the selected provider. Use approved documents only.")
            st.caption("Other OpenAI-compatible services can be configured by the Space owner.")
            if st.button("Reset workspace", icon=":material/restart_alt:"):
                reset()
                state.key_version += 1
                st.rerun()

if not state.files:
    welcome()
    files = st.file_uploader("Upload PDFs", type=["pdf"], accept_multiple_files=True,
                             key=f"start_{state.version}", label_visibility="collapsed")
    if files:
        with st.spinner("Preparing your documents…"):
            add_files([(f.name, f.getvalue()) for f in files])
    footer(provider)
else:
    count = len(state.files)
    section(f"{count} PDF{'s' if count != 1 else ''} in this session",
            f"{sum(n for _, n in state.files)} passages · Hybrid search")
    with st.expander("Documents", icon=":material/folder_open:"):
        for name, chunks in state.files:
            plain(f"{name}  ·  {chunks} passages")
        if st.button("Clear documents and chat"):
            reset()
            st.rerun()

    upload, action = st.columns(2)
    with upload:
        with st.popover("Add PDFs", use_container_width=True,
                        icon=":material/upload_file:"):
            files = st.file_uploader("Choose text PDFs", type=["pdf"], accept_multiple_files=True,
                                     key=f"files_{state.version}")
            st.caption("15 MB and 250 pages per file. Up to 5,000 passages per session. Scans require OCR.")
            if files:
                with st.spinner("Indexing documents…"):
                    add_files([(f.name, f.getvalue()) for f in files])

    with action:
        if state.history:
            st.download_button("Export conversation", transcript(), file_name="rag-notes.txt",
                               mime="text/plain", use_container_width=True, icon=":material/download:")
        else:
            if st.button("Clear workspace", icon=":material/delete_outline:", use_container_width=True):
                reset()
                st.rerun()

if "notice" in state:
    st.warning(state.pop("notice"))
if not token or not model:
    st.warning("Select a configured model or add a key in the provider menu.")
if state.history:
    for item in state.history:
        render(item)
    if st.button("Clear conversation", icon=":material/chat_bubble_outline:"):
        state.history = []
        state.agent.cache.clear()
        st.rerun()

question = None
if state.files:
    st.caption(f"{provider} receives your question and matching passages. Use public or approved files.")
    question = st.chat_input("Ask about your PDFs…", disabled=not (token and model), max_chars=2000)
if question and question.strip() and state.files and token and model:
    agent = state.agent
    identity = (provider, model, personal)
    if identity != state.get("identity"):
        agent.cache.clear()
        state.identity = identity
    start = perf_counter()
    try:
        with st.spinner("Finding the relevant passages…"):
            agent.llm = client(provider, model, token)
            result = agent.query_documents(question)
        timing = "Cached" if result.get("cached") else f"{perf_counter() - start:.1f} s"
        state.history.append(dict(question=question, answer=result["answer"], sources=result["sources"],
                                  provider=provider, model=model, timing=timing))
        st.rerun()
    except Exception as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status == 429 or "429" in str(exc):
            st.warning("Provider quota reached. Try later or switch providers.")
        else:
            st.error("Could not get an answer. Check the provider, model ID and key, then retry.")
    finally:
        agent.llm = None
