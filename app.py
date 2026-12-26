"""RAG • document-only Streamlit interface."""
from html import escape
import os
os.environ.setdefault("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
import streamlit as st

st.set_page_config(page_title="RAG · Document Q&A", page_icon=":material/layers:", layout="wide")

from rag_engine import Workspace, summarize
from src.interface import brand, section, style, welcome
from src.providers import SERVICES, settings

style()
state = st.session_state
state.setdefault("history", [])
state.setdefault("events", [])
state.setdefault("files", [])
state.setdefault("version", 0)
state.setdefault("provider", "Gemini")
state.setdefault("agent", None)
state.setdefault("key_version", 0)

def reset():
    state.agent = None
    state.files = []
    state.history = []
    state.events = []
    state.version += 1


def add_files(items):
    if not items:
        return
    if state.agent is None:
        # Indexing is local and does not require a generation key.
        state.agent = Workspace()
    notes = []
    for name, data in items:
        try:
            chunks = state.agent.add(name, data, ocr=ocr, tables=tables)
            if chunks:
                state.files = [(r["name"], len(r["docs"])) for r in state.agent.records.values()]
                state.history = []
                if state.agent.records[name]["version"] > 1:
                    notes.append("Updated document. Previous answers and cached results were cleared.")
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
        plain(item["answer"])
        def rate():
            item["metrics"]["rating"] = 1 if state["rate_"+item["id"]] else -1
        st.feedback("thumbs", key="rate_"+item["id"], on_change=rate)
        sources = item["sources"]
        with st.expander(f"View sources  ·  {len(sources)} passages"):
            for n, source in enumerate(sources, 1):
                if n > 1:
                    st.divider()
                plain(f"Source {n}  /  {source['source_file']}  v{source['version']}  /  Page {source['page']}")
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
                        state.agent.answers.local.clear()
                    st.rerun()
            else:
                model, token = default, server_key
                st.caption("Space model · " + model)
            st.caption("Questions and retrieved passages go to the selected provider. Use approved documents only.")
            st.caption("Other OpenAI-compatible services can be configured by the Space owner.")
            st.divider()
            semantic = st.toggle("Conservative semantic cache", value=True)
            rerank = st.toggle("Cross-encoder reranking", help="First use downloads a multilingual model.")
            tables = st.toggle("Extract tables", value=True)
            ocr = st.toggle("Read scanned pages", help="Enable before uploading. Up to 25 scanned pages per file.")
            choices = [n for n in SERVICES if n != provider and all(settings(n))]
            backup = st.selectbox("Fallback provider", ["Off"] + choices,
                                  help="If the first provider fails before sending text, the backup receives the same excerpts.")
            fallback = (backup, *settings(backup)) if backup != "Off" else None
            st.caption("Upload a revised PDF with the same filename to replace it. Session data resets when you reload.")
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
    st.markdown(f"""<div class="hint">15 MB and 250 pages per PDF · Enable OCR in the provider menu for scans<br>
    {provider} receives your question and matching passages.</div>
    <div class="foot"><a href="https://www.abinish.com/" target="_blank" rel="noopener">Abinish Jha</a>
    <span>·</span><a href="https://github.com/abinishjha1/ai-pipeline-langsmith" target="_blank" rel="noopener">View source ↗</a></div>""", unsafe_allow_html=True)
else:
    count = len(state.files)
    section(f"{count} PDF{'s' if count != 1 else ''} in this session",
            f"{sum(n for _, n in state.files)} passages · Hybrid search")
    with st.expander("Documents", icon=":material/folder_open:"):
        for name, chunks in state.files:
            plain(f"{name}  ·  v{state.agent.records[name]['version']}  ·  {chunks} passages")
        if st.button("Clear documents and chat"):
            reset()
            st.rerun()

    if state.events:
        with st.expander("Session analytics", icon=":material/monitoring:"):
            summary = summarize(state.events)
            a, b, c = st.columns(3)
            a.metric("Questions", summary["queries"])
            b.metric("Cache hits", f"{summary['hits']} ({summary['hit_rate']:.0%})")
            c.metric("Model attempts", summary["calls"])
            plain(f"{summary['tokens']:,} tokens used  ·  {summary['saved']:,} tokens avoided (estimate)  ·  {summary['seconds']:.2f}s average")
            cost = summary["cost"]
            plain(f"Estimated cost USD {cost:.6f}  ·  USD {cost/summary['queries']:.6f} per query" if cost is not None else "Cost unavailable without model prices.")
            st.caption(f"Helpful {summary['positive']}  ·  Not helpful {summary['negative']}. Token counts are estimated when the provider omits usage.")
            st.dataframe([{"Provider":r["provider"],"Cache":r["cache"],"Seconds":r["seconds"],"Tokens":r["tokens"],
                           "Estimated":r["estimated"],"Cited":r["cited"]} for r in state.events], hide_index=True)
    upload, action = st.columns(2)
    with upload:
        with st.popover("Add PDFs", use_container_width=True,
                        icon=":material/upload_file:"):
            files = st.file_uploader("Choose text PDFs", type=["pdf"], accept_multiple_files=True,
                                     key=f"files_{state.version}")
            st.caption("15 MB and 250 pages per file. Up to 5,000 passages per session. Enable scanned pages in the provider menu for OCR.")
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
        state.agent.answers.local.clear()
        st.rerun()

question = None
if state.files:
    st.caption(f"{provider} receives your question and matching passages. Use public or approved files.")
    question = st.chat_input("Ask about your PDFs…", disabled=not (token and model), max_chars=2000)
if question and question.strip() and state.files and token and model:
    try:
        with st.chat_message("user", avatar=":material/person:"):
            plain(question)
        with st.chat_message("assistant", avatar=":material/menu_book:"):
            st.caption("Draft · checking citations when complete")
            live = st.empty()
            partial = ""
            for event in state.agent.ask(question, state.history, (provider,model,token),
                                         fallback=fallback, semantic=semantic, rerank=rerank, personal=personal):
                if "text" in event:
                    partial += event["text"]
                    live.markdown(f'<div class="passage">{escape(partial)}</div>', unsafe_allow_html=True)
                else:
                    result = event["result"]
            live.empty()
        m = result["metrics"]
        timing = f"{m['seconds']:.1f} s" if m["cache"] == "miss" else m["cache"].title()+" cache"
        result.update(provider=m["provider"],model=m["model"],timing=timing)
        state.events.append(m)
        state.history.append(result)
        st.rerun()
    except Exception as exc:
        if "live" in locals():
            live.empty()
        if "429" in str(exc):
            st.warning("Provider quota reached. Try later or switch providers.")
        else:
            st.error("Check the model and key. If reranking is enabled, try disabling it.")
