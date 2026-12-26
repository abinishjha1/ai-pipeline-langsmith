"""Presentation helpers. Only trusted, static artwork goes into HTML."""
from base64 import b64encode

import streamlit as st


ART = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 224">
<defs>
<pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="#80ada7" opacity=".45"/></pattern>
<linearGradient id="card" x2="1" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#e6f4ed"/></linearGradient>
</defs>
<rect width="300" height="224" fill="url(#dots)"/>
<circle cx="150" cy="113" r="98" fill="#bce4d6"/>
<g transform="rotate(-14 130 112)"><rect x="61" y="37" width="125" height="159" rx="10" fill="#126d60"/>
<rect x="69" y="30" width="125" height="159" rx="10" fill="#5ebba4"/></g>
<g transform="rotate(8 155 110)"><rect x="92" y="24" width="130" height="169" rx="10" fill="#14473e" opacity=".13"/>
<rect x="92" y="18" width="130" height="169" rx="10" fill="url(#card)" stroke="#76ac9f"/>
<rect x="109" y="38" width="45" height="8" rx="4" fill="#157663"/>
<path d="M110 64h93m-93 14h79m-79 14h90m-90 31h83m-83 14h90m-90 14h57" stroke="#a0bdb7" stroke-width="5" stroke-linecap="round"/>
<path d="M108 92h57" stroke="#efb65f" stroke-width="10" opacity=".8"/></g>
<g transform="rotate(-4 190 132)"><path d="M215 155l36 39" stroke="#113e3b" stroke-width="16" stroke-linecap="round"/>
<circle cx="188" cy="129" r="39" fill="#f7fffc" stroke="#123e39" stroke-width="9"/>
<path d="M164 119h48m-48 12h43m-43 12h30" stroke="#4c9989" stroke-width="5" stroke-linecap="round"/>
<path d="M162 131h40" stroke="#ffd389" stroke-width="10"/></g>
<path d="M242 26q0 18 18 18-18 0-18 18 0-18-18-18 18 0 18-18M44 139q0 14 14 14-14 0-14 14 0-14-14-14 14 0 14-14" fill="#f2a73e"/></svg>"""


def style():
    st.markdown("""<style>
    :root {color-scheme:light}
    .stApp, [data-testid="stBottom"], [data-testid="stBottom"]>div {background:#fbfcfa!important;color:#193733!important}
    header[data-testid="stHeader"],#MainMenu,footer{display:none}
    .block-container,[data-testid="stBottomBlockContainer"]{max-width:995px;padding-left:4%;padding-right:4%}
    .block-container{padding-top:1.7rem;padding-bottom:5.6rem}
    .passage{white-space:pre-wrap;overflow-wrap:anywhere;color:#193c33!important;font:400 15px/1.6 sans-serif}
    .stApp [data-testid="stChatMessage"] :is(h1,h2,h3,h4,h5,h6,blockquote,td,th,strong){color:#123e36!important}
    .stApp [data-testid="stChatMessage"] a{color:#0d6655}
    .stApp [data-testid="stChatMessage"] [data-testid="stExpander"] .passage{font-size:14px}
    .brand{display:flex;align-items:center;gap:10px;font-size:26px;font-weight:740;letter-spacing:-1px;color:#123e36}
    .brand i{display:inline-flex;background:#126858;border-radius:10px;width:35px;height:35px;align-items:center;justify-content:center}
    .brand small{font:500 13px sans-serif;letter-spacing:.1px;color:#647970;border-left:1px solid #c9d6d0;margin-left:5px;padding-left:14px}
    .brand a{color:inherit;text-decoration:none}
    .hero{display:flex;align-items:center;justify-content:space-between;gap:9px;border-radius:22px;background:linear-gradient(108deg,#e4f3ec,#d6efe8);padding:22px 4.5%;margin:6px 0 1px;overflow:hidden}
    .hero img{width:32%;max-width:255px}
    .hero h1{font:normal clamp(33px,5vw,51px)/1.05 Georgia,serif;letter-spacing:-1.7px;color:#103c33;padding:12px 0}
    .hero h1 em{font-family:Georgia,serif;color:#167763}
    .hero p{color:#41685e;max-width:430px;font-size:15px;line-height:1.5;margin:0}
    .eyebrow{color:#176856;font-size:11px;letter-spacing:1.8px;font-weight:750;text-transform:uppercase}
    .section{display:flex;justify-content:space-between;align-items:center;font-weight:650;font-size:17px;color:#153b34;margin-top:7px}
    .section span{font-size:13px;font-weight:450;color:#5d756c}
    .stApp [data-testid="stCaptionContainer"] p{color:#566f66;font-size:13px}
    .stApp [data-testid="stChatMessage"]{background:white;border:1px solid #dee7e2;border-radius:16px;padding:18px;color:#173c34}
    .stApp [data-testid="stChatMessage"] p,.stApp [data-testid="stText"],.stApp [data-testid="stChatMessage"] li{color:#183e35}
    .stApp [data-testid="stChatMessage"] code{color:#195247;background:#e9f5ee}
    .stApp [data-testid="stChatMessage"] pre code{color:inherit;background:transparent}
    .stApp button[kind="secondary"],.stApp button[kind="primary"],.stApp button[data-testid="stPopoverButton"]{border-radius:12px;min-height:45px}
    .stApp button[kind="secondary"],.stApp button[data-testid="stPopoverButton"]{background:#fff;color:#19463c;border:1px solid #d4e0da}
    .stApp button[kind="secondary"]:hover,.stApp button[data-testid="stPopoverButton"]:hover{background:#f0faf5;border-color:#68a895;color:#125848}
    .stApp button[kind="primary"]{background:#136c5b;color:white;border:1px solid #136c5b}
    .stApp button[kind="primary"]:hover{background:#0d5346}
    .stApp button p{font-weight:550;font-size:14px}
    .stApp [data-testid="stExpander"] details{background:#fff;border-color:#dbe6df;color:#153b34;border-radius:12px}
    .stApp [data-testid="stExpander"] summary{color:#153b34}
    .stApp [data-testid="stExpander"] summary:hover{background:#eef7f2}
    .stApp [data-testid="stChatInput"]{border-radius:16px}
    .stApp [data-testid="stChatInput"] textarea{font-size:16px}
    .stApp [data-testid="stDownloadButton"] button{background:white;color:#164d41}
    .stApp [data-testid="stAlert"]{color:#163d34}
    @media(max-width:600px){.block-container{padding-top:1rem}.hero{padding:23px}.hero img{display:none}.hero h1{font-size:34px}.brand small{font-size:12px}.section span{font-size:11px}}
    </style>""", unsafe_allow_html=True)


def brand():
    st.markdown("""<div class="brand"><i><svg width="24" height="24" viewBox="0 0 24 24">
    <path d="M4 6l7 3v12l-7-3z" fill="#a8e7cc"/><path d="M13 9l7-3v12l-7 3z" fill="white"/>
    <path d="M5 3l7 3 7-3" stroke="white" stroke-width="1.7" fill="none"/></svg></i>Folio
    <small>Document Q&amp;A &nbsp; / &nbsp; <a href="https://www.abinish.com/" target="_blank" rel="noopener">Abinish Jha</a></small></div>""", unsafe_allow_html=True)


def welcome():
    art = b64encode(ART.encode()).decode()
    st.markdown(f"""<div class="hero"><div><div class="eyebrow">PDF research assistant</div>
    <h1>Ask your documents.<br><em>Check the source.</em></h1>
    <p>Find answers across your PDFs and see the passages behind each reply, down to the page.</p>
    </div><img alt="" src="data:image/svg+xml;base64,{art}"></div>""", unsafe_allow_html=True)


def section(label, note):
    st.markdown(f'<div class="section">{label}<span>{note}</span></div>', unsafe_allow_html=True)
