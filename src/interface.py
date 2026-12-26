"""Shared layout and accessible colours for the PDF workspace."""
import streamlit as st
from base64 import b64encode


def style():
    paper = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 84">
    <rect x="16" y="14" width="46" height="58" rx="6" fill="#dbe5ff" stroke="#a5bdff" stroke-width="1.6" transform="rotate(-15 39 42)"/>
    <rect x="33" y="8" width="46" height="61" rx="6" fill="#ecf2ff" stroke="#98b1fd" stroke-width="1.6" transform="rotate(13 56 38)"/>
    <path d="M32 6h25l14 14v46a6 6 0 0 1-6 6H32a6 6 0 0 1-6-6V12a6 6 0 0 1 6-6Z" fill="white" stroke="#5277ee" stroke-width="2"/>
    <path d="M57 6v10q0 4 4 4h10M36 30h24M36 38h16" fill="none" stroke="#6d8df3" stroke-width="2.5" stroke-linecap="round"/>
    <rect x="39" y="47" width="43" height="24" rx="6" fill="#2854da"/>
    <text x="60.5" y="63.5" font-family="Arial,sans-serif" font-size="13" font-weight="bold" fill="white" text-anchor="middle">PDF</text></svg>"""
    st.markdown("""<style>
    .stApp,[data-testid="stBottom"],[data-testid="stBottom"]>div{background:#fff!important;color:#162036}
    header[data-testid="stHeader"],#MainMenu,footer{display:none}
    .block-container,[data-testid="stBottomBlockContainer"]{max-width:950px;padding-left:5%;padding-right:5%}
    .block-container{padding-top:1.35rem;padding-bottom:3rem}
    .stApp [data-testid="stVerticalBlock"]{gap:1rem}
    .brand,.intro,.foot,.section,.hint,.passage{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}
    .brand{display:flex;align-items:center;gap:9px;font-size:24px;font-weight:760;letter-spacing:-1px;color:#10182b}
    .brand svg{width:33px;height:34px}
    .intro{text-align:center;border-top:1px solid #e9ecf2;padding:clamp(35px,8vh,86px) 0 13px}
    .intro h1{padding:0!important;color:#111b30;font-family:inherit;font-weight:700;letter-spacing:-.052em;font-size:clamp(32px,5.6vw,49px);line-height:1.13}
    .intro p{font:400 clamp(15px,2vw,17px)/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;color:#5d687d;margin:14px auto 0;max-width:540px}
    .stApp [data-testid="stFileUploader"]{max-width:660px;margin:0 auto}
    .stApp [data-testid="stFileUploaderDropzone"]{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;min-height:268px;background:#f7f9fe;border:1.5px dashed #afc0e6;border-radius:18px;padding:32px 12px;transition:background .15s}
    .stApp [data-testid="stFileUploaderDropzone"]:hover{border-color:#4770dc;background:#f1f5ff}
    .stApp [data-testid="stFileUploaderDropzone"]::before{content:"";display:block;background:url(data:image/svg+xml;base64,PAPER) center/contain no-repeat;width:84px;height:74px}
    .stApp [data-testid="stFileUploaderDropzoneInstructions"]{margin:0;display:flex;align-items:center;text-align:center;justify-content:center;padding:0}
    .stApp [data-testid="stFileUploaderDropzoneInstructions"]>span,.stApp [data-testid="stFileUploaderDropzoneInstructions"] svg,.stApp [data-testid="stFileUploaderDropzoneInstructions"] small{display:none}
    .stApp [data-testid="stFileUploaderDropzoneInstructions"] div{display:flex;align-items:center;justify-content:center;flex-direction:column}
    .stApp [data-testid="stFileUploaderDropzoneInstructions"] span{color:#162341;font-size:17px;font-weight:600}
    .stApp [data-testid="stFileUploaderDropzoneInstructions"]::after{content:""}
    .stApp [data-testid="stFileUploaderDropzone"] button{background:#2854da!important;color:white!important;border:1px solid #254fd2!important;border-radius:9px;min-height:42px;padding:7px 22px;margin:3px 0;box-shadow:0 2px 4px #214bb51a}
    .stApp [data-testid="stFileUploaderDropzone"] button:hover{background:#1b43bc!important}
    .hint{font-size:13px;color:#606d85;text-align:center;line-height:1.65;margin:-3px auto 0}
    .foot{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px;margin:clamp(22px,5vh,62px) auto 8px;font-size:13px;color:#68758c}
    .foot a{color:#4a5872!important;text-decoration:none;font-weight:500}
    .foot a:hover{color:#254fd2!important;text-decoration:underline}
    .section{border-top:1px solid #e9ecf2;padding-top:20px;display:flex;align-items:center;justify-content:space-between;font-size:17px;font-weight:650;color:#121f38}
    .section span{font-size:13px;font-weight:400;color:#5d687d}
    .passage{white-space:pre-wrap;overflow-wrap:anywhere;color:#1b2943!important;font-size:15px;line-height:1.65}
    .stApp [data-testid="stCaptionContainer"] p{color:#586882;font-size:13px}
    .stApp [data-testid="stChatMessage"]{background:#f7f9fc;border:1px solid #e7ebf3;border-radius:15px;padding:18px;color:#17253e}
    .stApp [data-testid="stChatMessage"] :is(h1,h2,h3,h4,h5,h6,p,li,strong,td,th,blockquote){color:#182744}
    .stApp [data-testid="stChatMessage"] a{color:#2854da}
    .stApp [data-testid="stChatMessage"] code{color:#183f92;background:#eaf0ff}
    .stApp button[kind="secondary"],.stApp button[data-testid="stPopoverButton"],.stApp [data-testid="stDownloadButton"] button{background:#fff;color:#21304b;border:1px solid #d9dfea;border-radius:10px;min-height:40px}
    .stApp button[kind="secondary"]:hover,.stApp button[data-testid="stPopoverButton"]:hover{border-color:#98afe9;background:#f5f8ff;color:#2147bb}
    .stApp button p{font-size:14px;font-weight:550}
    .stApp [data-testid="stExpander"] details,.stApp [data-testid="stExpander"] summary{background:#fff;border-color:#e3e8f2;color:#162341;border-radius:10px}
    .stApp [data-testid="stChatInput"]{border-radius:15px}
    .stApp [data-testid="stChatInput"] textarea{font-size:16px}
    .stApp .st-key-topbar [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:10px}
    .stApp .st-key-topbar [data-testid="stColumn"]{min-width:0!important;width:auto!important;flex:1!important}
    .stApp .st-key-topbar [data-testid="stColumn"]:last-child{flex:0 0 168px!important}
    @media(max-width:520px){.block-container{padding-top:1rem}.intro{padding:26px 0 5px}.intro p{max-width:320px}.stApp [data-testid="stFileUploaderDropzone"]{min-height:226px}.section span{font-size:11px}.foot{margin-top:16px}}
    </style>""".replace("PAPER", b64encode(paper.encode()).decode()), unsafe_allow_html=True)


def brand():
    st.markdown("""<div class="brand"><svg viewBox="0 0 34 34" aria-hidden="true">
    <path fill="#95afff" d="M1 24l16-8 16 8-16 8z"/>
    <path fill="#527ef5" d="M1 17l16-8 16 8-16 8z"/>
    <path fill="#214ed8" d="M1 10l16-8 16 8-16 8z"/></svg>RAG</div>""", unsafe_allow_html=True)


def welcome():
    st.markdown("""<div class="intro"><h1>Chat with your PDFs</h1>
    <p>Ask questions across documents and check each answer against the original pages.</p></div>""",
                unsafe_allow_html=True)


def section(label, note):
    st.markdown(f'<div class="section">{label}<span>{note}</span></div>', unsafe_allow_html=True)


def footer(provider):
    st.markdown(f"""<div class="hint">Text PDFs only &nbsp;·&nbsp; 15 MB and 250 pages per file<br>
    {provider} receives your question and matching passages.</div>
    <div class="foot"><a href="https://www.abinish.com/" target="_blank" rel="noopener">Abinish Jha</a>
    <span>·</span><a href="https://github.com/abinishjha1/ai-pipeline-langsmith" target="_blank" rel="noopener">View source ↗</a></div>""",
                unsafe_allow_html=True)
