"""
Custom CSS theme and reusable HTML UI helpers for AI Interviewer – Jordan.

Provides a dark navy and blue gradient dashboard aesthetic with rounded cards,
clean typography, vector icons, smooth hover transitions, and responsive layout.
"""

import html
import streamlit as st


CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg-deep: #060c1a;
    --bg-mid: #0b162c;
    --bg-card: rgba(15, 28, 52, 0.78);
    --bg-card-hover: rgba(20, 38, 70, 0.92);
    --border-subtle: rgba(59, 130, 246, 0.22);
    --border-bright: rgba(56, 189, 248, 0.55);
    --accent-blue: #3b82f6;
    --accent-cyan: #38bdf8;
    --text-primary: #f8fafc;
    --text-secondary: #cbd5e1;
    --text-muted: #94a3b8;
    --success: #10b981;
    --warning: #f59e0b;
}

/* Global App Background & Typography */
.stApp {
    background:
        radial-gradient(circle at 15% 10%, rgba(37, 99, 235, 0.20) 0%, transparent 42%),
        radial-gradient(circle at 85% 20%, rgba(14, 165, 233, 0.14) 0%, transparent 40%),
        linear-gradient(160deg, #050a16 0%, #0a1529 52%, #0d1d38 100%);
    color: var(--text-primary);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

/* Hide default Streamlit deploy bar & footer while keeping layout clean */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 1180px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4 {
    color: var(--text-primary) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    letter-spacing: -0.02em;
}

p, li, span, label, div {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* Top Brand Bar */
.brand-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.85rem 1.25rem;
    background: rgba(11, 22, 44, 0.72);
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    backdrop-filter: blur(12px);
    margin-bottom: 1.25rem;
}

.brand-left {
    display: flex;
    align-items: center;
    gap: 0.75rem;
}

.brand-logo {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, #2563eb, #0ea5e9);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.38);
}

.brand-title {
    font-weight: 700;
    font-size: 1.02rem;
    color: var(--text-primary);
    line-height: 1.2;
}

.brand-sub {
    font-size: 0.76rem;
    color: var(--accent-cyan);
    font-weight: 500;
}

.brand-pill {
    font-size: 0.76rem;
    font-weight: 600;
    color: #bae6fd;
    background: rgba(14, 165, 233, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.32);
    padding: 0.35rem 0.8rem;
    border-radius: 999px;
}

/* Hero Section */
.hero-card {
    background: linear-gradient(135deg, rgba(16, 33, 66, 0.90) 0%, rgba(10, 22, 46, 0.94) 100%);
    border: 1px solid rgba(59, 130, 246, 0.30);
    border-radius: 24px;
    padding: 3rem 2.5rem;
    box-shadow: 0 24px 60px rgba(2, 6, 23, 0.55);
    position: relative;
    overflow: hidden;
    margin-bottom: 1.75rem;
}

.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: rgba(37, 99, 235, 0.18);
    border: 1px solid rgba(96, 165, 250, 0.38);
    color: #93c5fd;
    font-size: 0.80rem;
    font-weight: 600;
    padding: 0.38rem 0.9rem;
    border-radius: 999px;
    margin-bottom: 1.1rem;
    letter-spacing: 0.03em;
    text-transform: uppercase;
}

.hero-title {
    font-size: clamp(2.1rem, 4vw, 3.25rem);
    font-weight: 800;
    line-height: 1.12;
    margin: 0 0 0.7rem 0;
    background: linear-gradient(90deg, #ffffff 0%, #bfdbfe 55%, #38bdf8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-subtitle {
    font-size: clamp(1.08rem, 2vw, 1.35rem);
    font-weight: 600;
    color: #e2e8f0;
    margin-bottom: 0.9rem;
}

.hero-desc {
    font-size: 0.98rem;
    color: var(--text-muted);
    max-width: 680px;
    line-height: 1.65;
    margin-bottom: 0;
}

/* Section Headings */
.section-header {
    margin: 2rem 0 1rem 0;
}

.section-kicker {
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--accent-cyan);
    margin-bottom: 0.25rem;
}

.section-title {
    font-size: 1.55rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0;
}

/* Responsive Card Grids */
.card-grid-3 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
    gap: 1.15rem;
    margin-bottom: 1.5rem;
}

.card-grid-2 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 1.15rem;
    margin-bottom: 1.5rem;
}

.glass-card {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 18px;
    padding: 1.45rem;
    transition: transform 0.24s ease, border-color 0.24s ease, box-shadow 0.24s ease, background 0.24s ease;
    height: 100%;
}

.glass-card:hover {
    transform: translateY(-4px);
    border-color: var(--border-bright);
    background: var(--bg-card-hover);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.55), 0 0 22px rgba(59, 130, 246, 0.16);
}

.step-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.35), rgba(14, 165, 233, 0.25));
    border: 1px solid rgba(96, 165, 250, 0.40);
    color: #93c5fd;
    font-weight: 700;
    font-size: 0.9rem;
    margin-bottom: 0.9rem;
}

.icon-box {
    width: 42px;
    height: 42px;
    border-radius: 12px;
    background: rgba(37, 99, 235, 0.18);
    border: 1px solid rgba(59, 130, 246, 0.32);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #60a5fa;
    margin-bottom: 0.9rem;
}

.card-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--text-primary);
    margin-bottom: 0.45rem;
}

.card-text {
    font-size: 0.90rem;
    color: var(--text-secondary);
    line-height: 1.6;
    margin: 0;
}

/* About Jordan Card */
.jordan-card {
    background: linear-gradient(135deg, rgba(15, 31, 61, 0.88), rgba(11, 22, 44, 0.92));
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 20px;
    padding: 1.75rem;
    display: flex;
    flex-wrap: wrap;
    gap: 1.5rem;
    align-items: center;
    margin-top: 0.5rem;
}

.jordan-avatar-ring {
    width: 82px;
    height: 82px;
    border-radius: 22px;
    background: linear-gradient(135deg, #2563eb, #06b6d4);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 12px 30px rgba(37, 99, 235, 0.4);
}

.jordan-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-top: 0.85rem;
}

.jordan-tag {
    font-size: 0.78rem;
    font-weight: 500;
    color: #cbd5e1;
    background: rgba(30, 58, 138, 0.35);
    border: 1px solid rgba(96, 165, 250, 0.25);
    padding: 0.28rem 0.7rem;
    border-radius: 999px;
}

/* Form Container & Streamlit Input Overrides */
.form-panel {
    background: rgba(13, 25, 48, 0.84);
    border: 1px solid var(--border-subtle);
    border-radius: 20px;
    padding: 1.6rem 1.75rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 18px 40px rgba(2, 6, 23, 0.45);
}

label, .stTextInput label, .stSelectbox label, .stRadio label {
    color: #e2e8f0 !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: rgba(15, 23, 42, 0.92) !important;
    border: 1px solid rgba(59, 130, 246, 0.32) !important;
    border-radius: 12px !important;
    color: #f8fafc !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: #38bdf8 !important;
    box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.20) !important;
}

/* Registration Input Visibility Fix */

/* Text input fields */
div[data-baseweb="base-input"] input,
div[data-baseweb="input"] input,
input {
    background-color: #0f1b33 !important;
    color: #f8fafc !important;
    -webkit-text-fill-color: #f8fafc !important;
    caret-color: #f8fafc !important;
}

/* Text areas */
div[data-baseweb="textarea"] textarea,
textarea {
    background-color: #0f1b33 !important;
    color: #f8fafc !important;
    -webkit-text-fill-color: #f8fafc !important;
    caret-color: #f8fafc !important;
}

/* Placeholder text */
input::placeholder,
textarea::placeholder {
    color: #94a3b8 !important;
    -webkit-text-fill-color: #94a3b8 !important;
    opacity: 1 !important;
}

/* Dropdown selected values */
div[data-baseweb="select"] > div {
    background-color: #0f1b33 !important;
    color: #f8fafc !important;
}

div[data-baseweb="select"] span {
    color: #f8fafc !important;
}

/* Dropdown menu */
div[data-baseweb="popover"],
ul[data-baseweb="menu"] {
    background-color: #0f1b33 !important;
}

/* Dropdown options */
li[data-baseweb="option"] {
    background-color: #0f1b33 !important;
    color: #f8fafc !important;
}

/* Dropdown hover */
li[data-baseweb="option"]:hover {
    background-color: #1e3a8a !important;
}
/* Primary & Secondary Streamlit Buttons */
div.stButton > button,
div.stFormSubmitButton > button {
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    padding: 0.62rem 1.2rem !important;
    transition: all 0.22s ease !important;
    border: 1px solid rgba(59, 130, 246, 0.35) !important;
    background: rgba(15, 29, 54, 0.85) !important;
    color: #e2e8f0 !important;
}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover {
    border-color: #38bdf8 !important;
    background: rgba(30, 58, 138, 0.55) !important;
    color: #ffffff !important;
    transform: translateY(-1px);
}

div.stButton > button[kind="primary"],
div.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #2563eb 0%, #0284c7 100%) !important;
    border: none !important;
    color: #ffffff !important;
    box-shadow: 0 10px 24px rgba(37, 99, 235, 0.35) !important;
}

div.stButton > button[kind="primary"]:hover,
div.stFormSubmitButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #1d4ed8 0%, #0369a1 100%) !important;
    box-shadow: 0 14px 28px rgba(14, 165, 233, 0.42) !important;
    transform: translateY(-2px);
}

/* Candidate Summary Chips */
.summary-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding: 1rem 1.25rem;
    background: rgba(15, 29, 54, 0.82);
    border: 1px solid var(--border-subtle);
    border-radius: 16px;
    margin-bottom: 1.25rem;
}

.summary-chip {
    background: rgba(30, 58, 138, 0.35);
    border: 1px solid rgba(96, 165, 250, 0.25);
    border-radius: 10px;
    padding: 0.45rem 0.85rem;
    font-size: 0.86rem;
    color: #e2e8f0;
}

.summary-chip strong {
    color: #7dd3fc;
    font-weight: 600;
}

/* Footer */
.app-footer {
    margin-top: 3rem;
    padding-top: 1.25rem;
    border-top: 1px solid rgba(59, 130, 246, 0.18);
    text-align: center;
    color: var(--text-muted);
    font-size: 0.83rem;
}
</style>
"""


ICONS = {
    "video": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="23 7 16 12 23 17 23 7"></polygon><rect x="1" y="5" width="15" height="14" rx="2" ry="2"></rect></svg>',
    "mic": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"></path><path d="M19 10v2a7 7 0 0 1-14 0v-2"></path><line x1="12" y1="19" x2="12" y2="23"></line><line x1="8" y1="23" x2="16" y2="23"></line></svg>',
    "brain": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-1.04Z"></path><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-1.04Z"></path></svg>',
    "chart": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>',
    "file": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>',
    "sliders": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="21" x2="4" y2="14"></line><line x1="4" y1="10" x2="4" y2="3"></line><line x1="12" y1="21" x2="12" y2="12"></line><line x1="12" y1="8" x2="12" y2="3"></line><line x1="20" y1="21" x2="20" y2="16"></line><line x1="20" y1="12" x2="20" y2="3"></line><line x1="1" y1="14" x2="7" y2="14"></line><line x1="9" y1="8" x2="15" y2="8"></line><line x1="17" y1="16" x2="23" y2="16"></line></svg>',
    "shield": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>',
    "user": '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>',
}


def apply_custom_theme() -> None:
    """Inject the dark navy and blue gradient CSS theme into Streamlit."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_brand_bar(active_page_label: str) -> None:
    """Render the top platform identity bar."""
    safe_label = html.escape(active_page_label)
    st.markdown(
        f"""
        <div class="brand-bar">
            <div class="brand-left">
                <div class="brand-logo">{ICONS["video"]}</div>
                <div>
                    <div class="brand-title">AI Interviewer – Jordan</div>
                    <div class="brand-sub">Interactive Mock Interview &amp; Evaluation Platform</div>
                </div>
            </div>
            <div class="brand-pill">{safe_label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_candidate_strip(details: dict) -> None:
    """Render a compact summary strip of the candidate's active registration details."""
    name = html.escape(details.get("name", ""))
    role = html.escape(details.get("role", ""))
    interview_type = html.escape(details.get("interview_type", ""))
    difficulty = html.escape(details.get("difficulty", ""))
    personality = html.escape(details.get("personality", ""))

    st.markdown(
        f"""
        <div class="summary-strip">
            <div class="summary-chip"><strong>Candidate:</strong> {name}</div>
            <div class="summary-chip"><strong>Role:</strong> {role}</div>
            <div class="summary-chip"><strong>Type:</strong> {interview_type}</div>
            <div class="summary-chip"><strong>Difficulty:</strong> {difficulty}</div>
            <div class="summary-chip"><strong>Interviewer:</strong> {personality}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
