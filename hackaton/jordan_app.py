"""
AI Interviewer – Jordan
Streamlit application entry point with Anam live video interviews
and Gemini-powered evaluation of the captured interview transcript.
"""

import html
import json
import re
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
# TRANSCRIPT EXTRACTION
# ==========================================

def _message_text(value):
    """Convert common Anam message content formats into readable text."""
    if value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    if isinstance(value, (int, float)):
        return str(value)

    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text_value = (
                    item.get("text")
                    or item.get("content")
                    or item.get("transcript")
                )
                if text_value:
                    parts.append(_message_text(text_value))
        return " ".join(part for part in parts if part).strip()

    if isinstance(value, dict):
        for key in ("text", "content", "transcript", "message"):
            if value.get(key):
                return _message_text(value[key])

    return ""


def build_transcript(messages):
    """
    Convert Anam message history into a transcript.

    Anam message-history object shapes can vary by SDK version. This supports
    common role/speaker and content/text fields without inventing missing text.
    """
    if not isinstance(messages, list):
        return ""

    transcript_lines = []

    for item in messages:
        if isinstance(item, str):
            text_value = item.strip()
            if text_value:
                transcript_lines.append(text_value)
            continue

        if not isinstance(item, dict):
            continue

        speaker = (
            item.get("role")
            or item.get("speaker")
            or item.get("sender")
            or item.get("name")
            or item.get("type")
            or "Speaker"
        )

        # Handle nested message objects as well as plain text fields.
        content_value = (
            item.get("content")
            or item.get("text")
            or item.get("transcript")
            or item.get("message")
            or item.get("utterance")
        )

        text_value = _message_text(content_value)

        # Some SDK payloads wrap the actual message in a nested "data" object.
        if not text_value and isinstance(item.get("data"), dict):
            nested = item["data"]
            content_value = (
                nested.get("content")
                or nested.get("text")
                or nested.get("transcript")
                or nested.get("message")
            )
            text_value = _message_text(content_value)
            speaker = (
                nested.get("role")
                or nested.get("speaker")
                or nested.get("sender")
                or speaker
            )

        if text_value:
            clean_speaker = str(speaker).replace("\n", " ").strip()
            transcript_lines.append(f"{clean_speaker}: {text_value}")

    return "\n".join(transcript_lines).strip()


# ==========================================
# GEMINI EVALUATION
# ==========================================

def _parse_gemini_json(response_text):
    """Parse JSON returned by Gemini, including responses wrapped in fences."""
    if not response_text:
        raise ValueError("Gemini returned an empty response.")

    result = response_text.strip()
    result = re.sub(r"^```(?:json)?\s*", "", result, flags=re.IGNORECASE)
    result = re.sub(r"\s*```$", "", result)

    try:
        parsed = json.loads(result)
    except json.JSONDecodeError:
        # Recover a JSON object if the model added a short sentence around it.
        start = result.find("{")
        end = result.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Gemini did not return valid JSON.")
        parsed = json.loads(result[start:end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("Gemini evaluation must be a JSON object.")

    return parsed


def evaluate_interview(transcript, details):
    """Evaluate only the supplied real interview transcript using Gemini."""
    if not transcript or not transcript.strip():
        raise ValueError("The interview transcript is empty. There is nothing to evaluate.")

    if "GEMINI_API_KEY" not in st.secrets:
        raise RuntimeError(
            "GEMINI_API_KEY is missing from Streamlit secrets. "
            "Add it to your .streamlit/secrets.toml file."
        )

    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

    prompt = f"""
You are an expert professional interview evaluator.

Evaluate the candidate using ONLY the actual interview transcript below.
Do not invent answers, experience, skills, questions, or facts that are not present.

Candidate Name: {details.get('name', 'Not provided')}
Job Role: {details.get('role', 'Not provided')}
Interview Type: {details.get('interview_type', 'Not provided')}
Difficulty: {details.get('difficulty', 'Not provided')}

Give integer scores from 0 to 100 for:
1. Overall Performance
2. Communication Skills
3. Technical Knowledge
4. Answer Quality

Also provide:
- strengths: a list of specific strengths supported by the transcript
- weaknesses: a list of specific weaknesses supported by the transcript
- mistakes: a list of important factual, technical, or reasoning mistakes; use an empty list if none are evident
- suggestions: a list of practical personalized improvement suggestions
- summary: a concise final evaluation

Rules:
- Evaluate according to the selected job role and interview type.
- Consider the selected difficulty.
- Do not assume confidence, body language, or visual behaviour from text alone.
- If the transcript contains too little evidence for a category, say so in the summary
  and use a cautious score rather than inventing evidence.
- Do not reward incorrect technical answers.
- Return ONLY one valid JSON object, without Markdown fences.

Required JSON keys:
{{
  "overall_score": 0,
  "communication_score": 0,
  "technical_score": 0,
  "answer_quality_score": 0,
  "strengths": [],
  "weaknesses": [],
  "mistakes": [],
  "suggestions": [],
  "summary": ""
}}

ACTUAL INTERVIEW TRANSCRIPT:
{transcript}
"""

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
    )

    report = _parse_gemini_json(getattr(response, "text", None))

    score_keys = (
        "overall_score",
        "communication_score",
        "technical_score",
        "answer_quality_score",
    )

    for key in score_keys:
        try:
            score = int(float(report.get(key, 0)))
        except (TypeError, ValueError):
            score = 0
        report[key] = max(0, min(100, score))

    for key in ("strengths", "weaknesses", "mistakes", "suggestions"):
        value = report.get(key, [])
        if isinstance(value, str):
            value = [value] if value.strip() else []
        if not isinstance(value, list):
            value = [str(value)]
        report[key] = [str(item) for item in value if str(item).strip()]

    report["summary"] = str(report.get("summary", "No summary was returned."))
    return report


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
    "evaluation_error": None,
}


def init_session_state() -> None:
    for key, default_val in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default_val


def reset_interview_session() -> None:
    for key, default_val in SESSION_DEFAULTS.items():
        st.session_state[key] = default_val


def go_to(page: str) -> None:
    st.session_state.current_page = page
    st.rerun()


def process_completed_interview(component_result):
    """Save Anam's final payload, create transcript, evaluate, and open results."""
    st.session_state.session_id = component_result.get("sessionId")
    st.session_state.raw_messages = component_result.get("messages") or []

    try:
        st.session_state.interview_duration_seconds = int(
            component_result.get("durationSeconds") or 0
        )
    except (TypeError, ValueError):
        st.session_state.interview_duration_seconds = 0

    st.session_state.interview_ended = True

    transcript = build_transcript(st.session_state.raw_messages)
    st.session_state.interview_transcript = transcript

    # Keep the completed session even if transcript parsing or Gemini fails.
    st.session_state.interview_report = None
    st.session_state.evaluation_error = None

    if not transcript:
        st.session_state.evaluation_error = (
            "Anam reported that the interview ended, but no readable message text "
            "was found in its message history. The raw payload is available below "
            "for diagnosis. The Anam message format may need a small mapping adjustment."
        )
    else:
        try:
            with st.spinner("Interview completed. Gemini is evaluating your actual answers..."):
                st.session_state.interview_report = evaluate_interview(
                    transcript,
                    st.session_state.candidate_details,
                )
        except Exception as exc:
            st.session_state.evaluation_error = str(exc)

    st.session_state.current_page = "results"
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
            go_to("register")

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
                <p class="card-text">Enter your name, job role, interview type, difficulty level, and preferred interviewer personality.</p>
            </div>
            <div class="glass-card">
                <div class="step-badge">02</div>
                <div class="card-title">Attend Live Video Interview</div>
                <p class="card-text">Speak naturally with Jordan via live camera and microphone. Jordan asks one question at a time.</p>
            </div>
            <div class="glass-card">
                <div class="step-badge">03</div>
                <div class="card-title">Review AI Performance Report</div>
                <p class="card-text">Your captured transcript is evaluated by Google Gemini after the session ends.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="section-header">
            <div class="section-kicker">Platform Capabilities</div>
            <h2 class="section-title">Features</h2>
        </div>
        <div class="card-grid-3">
            <div class="glass-card"><div class="icon-box">{ICONS["video"]}</div><div class="card-title">Realistic AI Video Avatar</div><p class="card-text">Live video conversation powered by Anam AI.</p></div>
            <div class="glass-card"><div class="icon-box">{ICONS["sliders"]}</div><div class="card-title">Role &amp; Difficulty Adaptation</div><p class="card-text">Questions tailored to the selected interview type and difficulty.</p></div>
            <div class="glass-card"><div class="icon-box">{ICONS["file"]}</div><div class="card-title">Automatic Transcript Capture</div><p class="card-text">Conversation history is captured from the Anam component.</p></div>
            <div class="glass-card"><div class="icon-box">{ICONS["brain"]}</div><div class="card-title">Gemini Transcript Evaluation</div><p class="card-text">Transcript-grounded feedback and scoring from Google Gemini.</p></div>
            <div class="glass-card"><div class="icon-box">{ICONS["chart"]}</div><div class="card-title">Visual Results Dashboard</div><p class="card-text">Scores, strengths, mistakes, and actionable recommendations.</p></div>
            <div class="glass-card"><div class="icon-box">{ICONS["shield"]}</div><div class="card-title">Secure Backend Architecture</div><p class="card-text">API credentials remain on the server using Streamlit secrets.</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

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
                    hiring conversations. Choose Friendly, Professional, or Strict interviewer
                    style and practise HR, technical, behavioural, or mixed interviews.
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
        if existing.get("interview_type") in interview_types else 0
    )
    default_diff_idx = (
        difficulties.index(existing["difficulty"])
        if existing.get("difficulty") in difficulties else 0
    )
    default_pers_idx = (
        personalities.index(existing["personality"])
        if existing.get("personality") in personalities else 1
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
                "Interview Type *", options=interview_types, index=default_type_idx
            )
        with col_d:
            difficulty = st.selectbox(
                "Difficulty Level *", options=difficulties, index=default_diff_idx
            )
        with col_e:
            personality = st.selectbox(
                "Interviewer Personality *", options=personalities, index=default_pers_idx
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
                st.session_state.evaluation_error = None

            st.session_state.candidate_details = new_details
            go_to("interview")


# ==========================================
# PAGE 3: LIVE ANAM VIDEO INTERVIEW ROOM
# ==========================================

def render_interview_page() -> None:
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
                    Your interview transcript has been processed for Gemini evaluation.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.interview_report:
            st.success("Your Gemini evaluation is ready.")
            if st.button("📊 View Results Dashboard", type="primary", use_container_width=True):
                go_to("results")
        elif st.session_state.evaluation_error:
            st.warning("The interview was captured, but evaluation could not be completed.")
            st.error(st.session_state.evaluation_error)
            if st.button("🔁 Retry Gemini Evaluation", type="primary"):
                transcript = st.session_state.interview_transcript or ""
                try:
                    with st.spinner("Retrying Gemini evaluation..."):
                        st.session_state.interview_report = evaluate_interview(
                            transcript, st.session_state.candidate_details
                        )
                    st.session_state.evaluation_error = None
                    go_to("results")
                except Exception as exc:
                    st.session_state.evaluation_error = str(exc)
                    st.error(str(exc))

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
        process_completed_interview(component_result)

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
# PAGE 4: RESULTS DASHBOARD
# ==========================================

def _render_feedback_list(title, items, empty_message):
    st.markdown(f"#### {title}")
    if items:
        for item in items:
            st.markdown(f"- {item}")
    else:
        st.write(empty_message)


def render_results_page() -> None:
    details = st.session_state.candidate_details

    if details:
        render_candidate_strip(details)

    report = st.session_state.interview_report

    st.markdown(
        """
        <div class="section-header">
            <div class="section-kicker">Results &amp; Evaluation</div>
            <h2 class="section-title">Performance Dashboard</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not st.session_state.interview_ended:
        st.info("No completed interview is available yet. Complete a live interview with Jordan first.")
        if st.button("📝 Go to Registration", type="primary"):
            go_to("register")
        return

    if st.session_state.evaluation_error:
        st.warning("Your interview ended, but Gemini evaluation is not ready.")
        st.error(st.session_state.evaluation_error)

        if st.session_state.raw_messages:
            with st.expander("View captured Anam message data"):
                st.json(st.session_state.raw_messages)

        if st.button("🔁 Retry Evaluation", type="primary"):
            transcript = st.session_state.interview_transcript or ""
            if not transcript:
                st.error("No readable transcript is available to evaluate.")
            else:
                try:
                    with st.spinner("Gemini is evaluating your interview..."):
                        st.session_state.interview_report = evaluate_interview(
                            transcript, details
                        )
                    st.session_state.evaluation_error = None
                    st.rerun()
                except Exception as exc:
                    st.session_state.evaluation_error = str(exc)
                    st.error(str(exc))
        return

    if not report:
        st.info("The interview is complete, but no evaluation report is available.")
        return

    st.success("Evaluation generated from your captured interview transcript.")

    st.markdown(f"### Candidate: {details.get('name', 'Candidate')}")
    st.write(
        f"**Target role:** {details.get('role', 'Not provided')}  \n"
        f"**Interview type:** {details.get('interview_type', 'Not provided')}  \n"
        f"**Difficulty:** {details.get('difficulty', 'Not provided')}"
    )

    score_col1, score_col2, score_col3, score_col4 = st.columns(4)
    score_items = [
        ("Overall Performance", "overall_score"),
        ("Communication", "communication_score"),
        ("Technical Knowledge", "technical_score"),
        ("Answer Quality", "answer_quality_score"),
    ]

    for column, (label, key) in zip(
        (score_col1, score_col2, score_col3, score_col4), score_items
    ):
        with column:
            column.metric(label, f"{report.get(key, 0)}/100")
            column.progress(int(report.get(key, 0)) / 100)

    st.markdown("---")
    left, right = st.columns(2)

    with left:
        _render_feedback_list(
            "💪 Strengths",
            report.get("strengths", []),
            "No specific strengths were identified in the transcript.",
        )
        _render_feedback_list(
            "⚠️ Weaknesses",
            report.get("weaknesses", []),
            "No specific weaknesses were identified in the transcript.",
        )

    with right:
        _render_feedback_list(
            "❗ Important Mistakes",
            report.get("mistakes", []),
            "No important mistakes were identified in the transcript.",
        )
        _render_feedback_list(
            "🚀 Personalized Improvement Suggestions",
            report.get("suggestions", []),
            "No additional suggestions were returned.",
        )

    st.markdown("### 📝 Final Summary")
    st.write(report.get("summary", "No summary was returned."))

    if st.session_state.interview_transcript:
        with st.expander("View actual interview transcript"):
            st.text(st.session_state.interview_transcript)

    if st.session_state.session_id:
        st.caption(f"Anam Session ID: {st.session_state.session_id}")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("🔄 Start Another Interview", type="primary", use_container_width=True):
            reset_interview_session()
            go_to("register")
    with col_b:
        if st.button("🏠 Back to Home", use_container_width=True):
            go_to("home")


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
