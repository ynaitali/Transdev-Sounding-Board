"""Local visual assets and escaped, presentation-only UI fragments."""
from base64 import b64encode
from functools import lru_cache
from html import escape
import re
from pathlib import Path
import streamlit as st

ASSETS = Path(__file__).resolve().parent / 'assets'

@lru_cache(maxsize=1)
def stylesheet(asset_revision: int = 0) -> str:
    font = b64encode((ASSETS / 'Manrope.ttf').read_bytes()).decode('ascii')
    return '<style>@font-face{font-family:Manrope;src:url(data:font/ttf;base64,' + font + ") format('truetype');font-weight:200 800;font-display:swap;}\n" + (ASSETS / 'workbench.css').read_text() + '</style>'


def apply_style():
    st.html(stylesheet((ASSETS / 'workbench.css').stat().st_mtime_ns))


def brand():
    logo = b64encode((ASSETS / 'transdev-logo.svg').read_bytes()).decode('ascii')
    st.html(f'<div class="brand"><img src="data:image/svg+xml;base64,{logo}" alt="Transdev" width="164">'
            '<div class="brand-rule"></div><p class="brand-product">Sounding board</p>'
            '<p class="brand-description">Innovation, in context.</p></div>')


def page_header(kicker: str, title: str, description: str):
    st.html(f'<div class="page-kicker">{escape(kicker)}</div>')
    st.title(title)
    st.write(description)


def section_heading(number: str, title: str):
    st.html(f'<div class="section-heading"><span>{escape(number)}</span><h2>{escape(title)}</h2></div>')


def field_guide():
    st.html('''<aside class="field-guide" aria-label="How to use this workspace">
        <p class="eyebrow">BEFORE YOU BEGIN</p>
        <h2>Think beyond<br>the passenger.</h2>
        <p>A small change on a bus can reach a workshop, a depot, a driver’s whole shift.</p>
        <ol class="route-list">
            <li><span>01</span><div><strong>Describe the change</strong><p>What would be different in daily operation?</p></div></li>
            <li><span>02</span><div><strong>Set the scope</strong><p>Choose the topics and systems it touches.</p></div></li>
            <li><span>03</span><div><strong>Find the right people</strong><p>Take the questions to those who own the work.</p></div></li>
        </ol>
        <div class="guide-footnote">A starting point for consultation.<br>Every consequence still needs validation.</div>
    </aside>''')


def markdown_literal(text: str) -> str:
    """Escape user-editable registry text so Markdown renders it literally."""
    return re.sub(r'([\\`*_{}\[\]()#+\-.!|<>~$])', r'\\\1', text)


def consultation_note(number: int, name: str, department: str, questions: list[str]):
    department_line = f'<p class="note-department">{escape(department)}</p>' if department != name else ''
    st.html(f'<article class="consultation-note"><span class="note-number">{number:02}</span><div>'
            f'{department_line}<h3>{escape(name)}</h3>'
            f'<p class="note-remit">{escape(" ".join(questions))}</p></div></article>')


def sidebar_context(revision: int):
    st.html(f'''<div class="sidebar-context"><span class="status-dot"></span> Illustrative workspace
        <p>Example roles. Unverified inputs.<br>Use these questions to start a conversation.</p>
        <div class="revision-label">KNOWLEDGE REVISION {revision:02}</div></div>''')
