"""
AI Interviewer – Jordan
Streamlit application entry point (Phase 3: Anam AI Live Video Integration).

Preserves Phase 2 UI/navigation from main.py, integrates services/anam_service.py
and components/anam_interview, uses ui/styles.py, and keeps the original Gemini
evaluation logic intact for Phases 5-6.
"""

import html
import json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from google import genai

from services.anam_service import (
    AnamServiceError,
    build_initial_greeting,
    create_anam_session_token,
)
from ui.styles import (
    ICONS,
    apply_custom_theme,
    render_brand_bar,
    render_candidate_strip,
)


# ==========================================
# PAGE CONFIGURATION & COMPONENT SETUP
# ==========================================

st.set_page_config(
    page_title="AI Interviewer – Jordan",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_custom_theme()

_ANAM_COMPONENT_DIR = Path(__file__).resolve().parent / "components" / "anam_interview"
anam_interview_component = components.declare_component(
    "anam_interview",
    path=str(_ANAM_COMPONENT_DIR),
)


# ==========================================
# PRESERVED GEMINI EVALUATION LOGIC
# (Connected to live transcripts in Phase 5)
# ==========================================

def evaluate_interview(transcript, details):
    """Evaluate an actual interview transcript using Google Gemini."""
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

    prompt = f"""
You are an expert professional interview evaluator.

Evaluate the candidate using ONLY the actual interview transcript.

Candidate Name: {details['name']}
Job Role: {details['role']}
Interview Type: {details['interview_type']}
Difficulty: {details['difficulty']}

Evaluate these categories with scores out of 100:

1. Overall Performance
2. Communication Skills
3. Technical Knowledge
4. Answer Quality

Also provide:

- Strengths
- Weaknesses
- Important Mistakes
- Personalized Improvement Suggestions
- Final Summary

Rules:

- Evaluate according to the selected job role.
- Consider the selected interview difficulty.
- Do not invent answers or information.
- Do not assume confidence from text alone.
- Scores must be realistic estimates.
- Do not reward incorrect technical answers.

Return ONLY valid JSON.

Use these keys:

overall_score
communication_score
technical_score
answer_quality_score
strengths
weaknesses
mistakes
suggestions
summary

INTERVIEW TRANSCRIPT:

{transcript}
"""

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
    )

    if not response.text:
        raise Exception("Gemini returned an empty response.")

    result = response.text.strip()

    if result.startswith("```"):
        result = result.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    return json.loads(result)


# ==========================================
# SESSION STATE MANAGEMENT
# ==========================================

SESSION_DEFAULTS = {
    "current_page": "home",
    "candidate_details": {},
    "anam_session_token": None,
    "anam_error": None,
    "session_id": None,
    "interview_ended": False,
    "interview_duration_seconds": 0,
    "raw_messages": [],
    "interview_transcript": None,
    "interview_report": None,
}


def init_session_state() -> None:
    """Initialize all required session state keys safely."""
    for key, default_val in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default_val


def reset_interview_session() -> None:
    """Reset candidate and interview session data to start fresh."""
    for key, default_val in SESSION_DEFAULTS.items():
        st.session_state[key] = default_val


def go_to(page: str) -> None:
    """Navigate cleanly to a target page and rerun Streamlit."""
    st.session_state.current_page = page
    st.rerun()


init_session_state()


# ==========================================
# TOP NAVIGATION BAR
# ==========================================

PAGE_LABELS = {
    "home": "Home",
    "register": "Candidate Registration",
    "interview": "Live Interview Room",
    "results": "Results Dashboard",
}

render_brand_bar(PAGE_LABELS.get(st.session_state.current_page, "Home"))

nav_col1, nav_col2, nav_col3, nav_col4 = st.columns(4)
with nav_col1:
    if st.button(
        "🏠 Home",
        use_container_width=True,
        type="primary" if st.session_state.current_page == "home" else "secondary",
    ):
        go_to("home")

with nav_col2:
    if st.button(
        "📝 Registration",
        use_container_width=True,
        type="primary" if st.session_state.current_page == "register" else "secondary",
    ):
        go_to("register")

with nav_col3:
    has_candidate = bool(st.session_state.candidate_details)
    if st.button(
        "🎥 Interview Room",
        use_container_width=True,
        type="primary" if st.session_state.current_page == "interview" else "secondary",
    ):
        if has_candidate:
            go_to("interview")
        else:
            st.session_state.current_page = "register"
            st.rerun()

with nav_col4:
    if st.button(
        "📊 Results",
        use_container_width=True,
        type="primary" if st.session_state.current_page == "results" else "secondary",
    ):
        go_to("results")

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)


# ==========================================
# PAGE 1: HOME PAGE
# ==========================================

def render_home_page() -> None:
    """Render the landing page with hero, How It Works, Features, and About Jordan."""
    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-badge">AI-Powered Mock Interview Platform</div>
            <h1 class="hero-title">AI VIDEO INTERVIEWER</h1>
            <div class="hero-subtitle">Practice smarter. Interview better. Get hired.</div>
            <p class="hero-desc">
                Prepare for real-world HR, technical, and behavioral rounds through realistic
                face-to-face video conversations with Jordan, your adaptive AI interviewer,
                followed by structured, transcript-grounded feedback powered by Google Gemini.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta_col1, cta_col2, _ = st.columns([1.2, 1.2, 2.6])
    with cta_col1:
        if st.button("🚀 Start Interview", type="primary", use_container_width=True):
            go_to("register")
    with cta_col2:
        if st.button("👤 Configure Session", use_container_width=True):
            go_to("register")

    # --- HOW IT WORKS ---
    st.markdown(
        """
        <div class="section-header">
            <div class="section-kicker">Simple 3-Step Workflow</div>
            <h2 class="section-title">How It Works</h2>
        </div>
        <div class="card-grid-3">
            <div class="glass-card">
                <div class="step-badge">01</div>
                <div class="card-title">Set Your Target Role</div>
                <p class="card-text">
                    Enter your name, job role, interview type, difficulty level, and preferred
                    interviewer personality before entering the room.
                </p>
            </div>
            <div class="glass-card">
                <div class="step-badge">02</div>
                <div class="card-title">Attend Live Video Interview</div>
                <p class="card-text">
                    Speak naturally with Jordan via live camera and microphone. Jordan asks one
                    question at a time and adapts with relevant follow-ups.
                </p>
            </div>
            <div class="glass-card">
                <div class="step-badge">03</div>
                <div class="card-title">Review AI Performance Report</div>
                <p class="card-text">
                    Your transcript is captured automatically when the session ends and evaluated
                    by Google Gemini across key hiring dimensions.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- FEATURES SECTION ---
    st.markdown(
        f"""
        <div class="section-header">
            <div class="section-kicker">Platform Capabilities</div>
            <h2 class="section-title">Features</h2>
        </div>
        <div class="card-grid-3">
            <div class="glass-card">
                <div class="icon-box">{ICONS["video"]}</div>
                <div class="card-title">Realistic AI Video Avatar</div>
                <p class="card-text">
                    Lifelike video conversation powered by Anam AI so you can practice pacing,
                    clarity, and composure in a realistic interview room.
                </p>
            </div>
            <div class="glass-card">
                <div class="icon-box">{ICONS["sliders"]}</div>
                <div class="card-title">Role &amp; Difficulty Adaptation</div>
                <p class="card-text">
                    Tailored questions across HR, Technical, Behavioral, and Mixed formats for
                    Beginner, Intermediate, and Advanced candidates.
                </p>
            </div>
            <div class="glass-card">
                <div class="icon-box">{ICONS["file"]}</div>
                <div class="card-title">Automatic Transcript Capture</div>
                <p class="card-text">
                    Every question and answer is recorded in chronological order automatically
                    without manual copy-pasting.
                </p>
            </div>
            <div class="glass-card">
                <div class="icon-box">{ICONS["brain"]}</div>
                <div class="card-title">Gemini Transcript Evaluation</div>
                <p class="card-text">
                    Objective scoring on Technical Knowledge, Communication, Relevance, Answer
                    Quality, and Problem Solving based strictly on what you said.
                </p>
            </div>
            <div class="glass-card">
                <div class="icon-box">{ICONS["chart"]}</div>
                <div class="card-title">Visual Results Dashboard</div>
                <p class="card-text">
                    Clear category charts, strengths, mistakes, and actionable recommendations
                    displayed automatically after evaluation.
                </p>
            </div>
            <div class="glass-card">
                <div class="icon-box">{ICONS["shield"]}</div>
                <div class="card-title">Secure Backend Architecture</div>
                <p class="card-text">
                    API credentials stay safely on the server via Streamlit secrets—never exposed
                    in browser JavaScript.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- ABOUT THE AI INTERVIEWER ---
    st.markdown(
        f"""
        <div class="section-header">
            <div class="section-kicker">Your Virtual Interviewer</div>
            <h2 class="section-title">About the AI Interviewer</h2>
        </div>
        <div class="jordan-card">
            <div class="jordan-avatar-ring">{ICONS["user"]}</div>
            <div style="flex: 1; min-width: 260px;">
                <h3 style="margin: 0 0 0.4rem 0; font-size: 1.3rem;">Meet Jordan</h3>
                <p class="card-text">
                    Jordan is your Anam AI-powered virtual interviewer designed to mirror real
                    hiring conversations. Whether you choose a <strong>Friendly</strong>,
                    <strong>Professional</strong>, or <strong>Strict</strong> interviewer style,
                    Jordan opens professionally, asks focused single questions, listens for your
                    response, and follows up on your answers—never revealing scores mid-interview.
                </p>
                <div class="jordan-tags">
                    <span class="jordan-tag">HR Rounds</span>
                    <span class="jordan-tag">Technical Screening</span>
                    <span class="jordan-tag">Behavioral STAR Probes</span>
                    <span class="jordan-tag">Mixed Interviews</span>
                    <span class="jordan-tag">Adaptive Follow-Ups</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================
# PAGE 2: CANDIDATE REGISTRATION
# ==========================================

def validate_registration(name: str, role: str) -> list[str]:
    """Validate candidate registration inputs and return a list of error messages."""
    errors = []
    clean_name = name.strip()
    clean_role = role.strip()

    if not clean_name:
        errors.append("Candidate Name is required.")
    elif len(clean_name) < 2:
        errors.append("Candidate Name must be at least 2 characters long.")
    elif clean_name.isdigit():
        errors.append("Candidate Name cannot consist only of numbers.")

    if not clean_role:
        errors.append("Job Role is required.")
    elif len(clean_role) < 2:
        errors.append("Job Role must be at least 2 characters long.")
    elif clean_role.isdigit():
        errors.append("Job Role cannot consist only of numbers.")

    return errors


def render_registration_page() -> None:
    """Render and validate the candidate registration form."""
    st.markdown(
        """
        <div class="section-header" style="margin-top: 0.25rem;">
            <div class="section-kicker">Step 1 of 3</div>
            <h2 class="section-title">Candidate Registration</h2>
            <p class="card-text" style="margin-top: 0.35rem;">
                Customize your session so Jordan tailors questions to your target role and experience level.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    existing = st.session_state.candidate_details

    interview_types = [
        "HR Interview",
        "Technical Interview",
        "Behavioral Interview",
        "Mixed Interview",
    ]
    difficulties = ["Beginner", "Intermediate", "Advanced"]
    personalities = ["Friendly", "Professional", "Strict"]

    default_type_idx = (
        interview_types.index(existing["interview_type"])
        if existing.get("interview_type") in interview_types
        else 0
    )
    default_diff_idx = (
        difficulties.index(existing["difficulty"])
        if existing.get("difficulty") in difficulties
        else 0
    )
    default_pers_idx = (
        personalities.index(existing["personality"])
        if existing.get("personality") in personalities
        else 1
    )

    with st.form("candidate_registration_form", clear_on_submit=False):
        st.markdown('<div class="form-panel">', unsafe_allow_html=True)

        col_a, col_b = st.columns(2)
        with col_a:
            candidate_name = st.text_input(
                "Candidate Name *",
                value=existing.get("name", ""),
                placeholder="e.g., Aarav Sharma",
                max_chars=80,
            )
        with col_b:
            job_role = st.text_input(
                "Target Job Role *",
                value=existing.get("role", ""),
                placeholder="e.g., Python Developer, AI/ML Intern",
                max_chars=100,
            )

        col_c, col_d, col_e = st.columns(3)
        with col_c:
            interview_type = st.selectbox(
                "Interview Type *",
                options=interview_types,
                index=default_type_idx,
            )
        with col_d:
            difficulty = st.selectbox(
                "Difficulty Level *",
                options=difficulties,
                index=default_diff_idx,
            )
        with col_e:
            personality = st.selectbox(
                "Interviewer Personality *",
                options=personalities,
                index=default_pers_idx,
            )

        st.markdown("</div>", unsafe_allow_html=True)

        btn_col1, btn_col2, _ = st.columns([1.2, 1.5, 2.3])
        with btn_col1:
            back_clicked = st.form_submit_button("← Back to Home", use_container_width=True)
        with btn_col2:
            submit_clicked = st.form_submit_button(
                "Continue to Interview Room →",
                type="primary",
                use_container_width=True,
            )

    if back_clicked:
        go_to("home")

    if submit_clicked:
        errors = validate_registration(candidate_name, job_role)
        if errors:
            for err in errors:
                st.error(err)
        else:
            new_details = {
                "name": candidate_name.strip(),
                "role": job_role.strip(),
                "interview_type": interview_type,
                "difficulty": difficulty,
                "personality": personality,
            }
            if new_details != st.session_state.candidate_details:
                st.session_state.anam_session_token = None
                st.session_state.anam_error = None
                st.session_state.session_id = None
                st.session_state.interview_ended = False
                st.session_state.interview_duration_seconds = 0
                st.session_state.raw_messages = []
                st.session_state.interview_transcript = None
                st.session_state.interview_report = None
            st.session_state.candidate_details = new_details
            go_to("interview")


# ==========================================
# PAGE 3: LIVE ANAM VIDEO INTERVIEW ROOM
# ==========================================

def render_interview_page() -> None:
    """Render the live Anam AI video interview room with Jordan."""
    details = st.session_state.candidate_details
    if not details:
        st.warning("No candidate profile found. Please register first.")
        if st.button("Go to Registration", type="primary"):
            go_to("register")
        return

    render_candidate_strip(details)

    if st.session_state.interview_ended:
        turns = len(st.session_state.raw_messages or [])
        mins, secs = divmod(st.session_state.interview_duration_seconds, 60)
        duration_label = f"{mins:02d}:{secs:02d}"
        session_info = html.escape(str(st.session_state.session_id or "Captured locally"))
        st.markdown(
            f"""
            <div class="glass-card" style="margin-bottom: 1.25rem;">
                <div class="section-kicker">Session Completed</div>
                <h3 style="margin: 0.25rem 0 0.6rem 0;">Interview with Jordan Ended</h3>
                <p class="card-text">
                    Duration: <strong>{duration_label}</strong> &nbsp;|&nbsp;
                    Turns Captured: <strong>{turns}</strong> &nbsp;|&nbsp;
                    Anam Session ID: <code>{session_info}</code>
                </p>
                <p class="card-text" style="margin-top: 0.6rem;">
                    Automatic server-side transcript retrieval, SQLite storage, Gemini AI evaluation,
                    and the visual Results Dashboard will be connected in <strong>Phases 4–6</strong>.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        col1, col2, _ = st.columns([1.4, 1.4, 2.2])
        with col1:
            if st.button("🔄 Start a New Interview", type="primary", use_container_width=True):
                reset_interview_session()
                go_to("register")
        with col2:
            if st.button("🏠 Back to Home", use_container_width=True):
                go_to("home")
        return

    if not st.session_state.anam_session_token and not st.session_state.anam_error:
        with st.spinner("Preparing your live Anam AI interview room with Jordan..."):
            try:
                st.session_state.anam_session_token = create_anam_session_token(details)
            except AnamServiceError as exc:
                st.session_state.anam_error = str(exc)

    if st.session_state.anam_error:
        st.error(f"Unable to initialize Anam AI session: {st.session_state.anam_error}")
        err_col1, err_col2, _ = st.columns([1.3, 1.3, 2.4])
        with err_col1:
            if st.button("🔁 Retry Connection", type="primary", use_container_width=True):
                st.session_state.anam_error = None
                st.session_state.anam_session_token = None
                st.rerun()
        with err_col2:
            if st.button("✏️ Edit Candidate Details", use_container_width=True):
                go_to("register")
        return

    component_result = anam_interview_component(
        session_token=st.session_state.anam_session_token,
        candidate_details=details,
        initial_greeting=build_initial_greeting(details),
        key="jordan_live_studio",
    )

    if isinstance(component_result, dict) and component_result.get("status") == "ended":
        st.session_state.session_id = component_result.get("sessionId")
        st.session_state.raw_messages = component_result.get("messages") or []
        st.session_state.interview_duration_seconds = int(
            component_result.get("durationSeconds") or 0
        )
        st.session_state.interview_ended = True
        st.rerun()

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
    col1, col2, col3, _ = st.columns([1.3, 1.3, 1.4, 1.0])
    with col1:
        if st.button("✏️ Edit Details", use_container_width=True):
            go_to("register")
    with col2:
        if st.button("🔁 New Session Token", use_container_width=True):
            st.session_state.anam_session_token = None
            st.session_state.anam_error = None
            st.rerun()
    with col3:
        if st.button("🔄 Start a New Interview", use_container_width=True):
            reset_interview_session()
            go_to("register")


# ==========================================
# PAGE 4: RESULTS DASHBOARD (PHASE 6 SHELL)
# ==========================================

def render_results_page() -> None:
    """Render the results placeholder until a real interview is completed and evaluated."""
    if st.session_state.candidate_details:
        render_candidate_strip(st.session_state.candidate_details)

    st.markdown(
        """
        <div class="glass-card" style="margin-bottom: 1.25rem;">
            <div class="section-kicker">Results &amp; Evaluation</div>
            <h3 style="margin: 0.25rem 0 0.6rem 0;">No Completed Interview Yet</h3>
            <p class="card-text">
                Evaluation results are generated exclusively from your real interview transcript
                using Google Gemini—never hardcoded or simulated. Complete a live interview with
                Jordan and proceed through Phases 4–6 to view your performance dashboard here.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("📝 Go to Registration", type="primary"):
        go_to("register")


# ==========================================
# PAGE ROUTER & FOOTER
# ==========================================

page = st.session_state.current_page

if page == "home":
    render_home_page()
elif page == "register":
    render_registration_page()
elif page == "interview":
    render_interview_page()
elif page == "results":
    render_results_page()
else:
    render_home_page()

st.markdown(
    """
    <div class="app-footer">
        AI Interviewer – Jordan &nbsp;|&nbsp; Powered by Anam AI &amp; Google Gemini
    </div>
    """,
    unsafe_allow_html=True,
)
