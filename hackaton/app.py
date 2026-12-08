import streamlit as st
import streamlit.components.v1 as components
from google import genai
import requests
import json
import time


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Video Interviewer",
    page_icon="🎥",
    layout="wide"
)


# ==========================================
# TAVUS CONFIGURATION
# ==========================================

TAVUS_API = "https://tavusapi.com"

# Your existing Jordan IDs
JORDAN_PAL_ID = "pa73fdc5f9d4"
JORDAN_FACE_ID = "r8fbdfb197a8"


# ==========================================
# GEMINI EVALUATION
# ==========================================

def evaluate_interview(transcript, details):

    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )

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
        contents=prompt
    )

    if not response.text:
        raise Exception("Gemini returned an empty response.")

    result = response.text.strip()

    if result.startswith("```"):
        result = result.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    return json.loads(result)


# ==========================================
# CREATE TAVUS CONVERSATION
# ==========================================

def create_tavus_conversation(details):

    url = f"{TAVUS_API}/v2/conversations"

    headers = {
        "x-api-key": st.secrets["TAVUS_API_KEY"],
        "Content-Type": "application/json"
    }

    payload = {
        "pal_id": JORDAN_PAL_ID,
        "face_id": JORDAN_FACE_ID,

        "conversation_name": (
            details["name"] + " Interview"
        ),

        "custom_greeting": (
            f"Hello {details['name']}! "
            "Welcome to your interview. "
            "I'm Jordan, and I'll be conducting your interview today."
        ),

        "conversational_context": f"""
You are Jordan, a professional AI video interviewer.

Candidate Name: {details['name']}
Job Role: {details['role']}
Interview Type: {details['interview_type']}
Difficulty: {details['difficulty']}
Interviewer Personality: {details['personality']}

Conduct a realistic professional interview.

Ask one question at a time.

Wait for the candidate's answer before asking
the next question.

Adapt your questions to the candidate's job role
and selected difficulty.

Maintain the selected interviewer personality.

Ask relevant follow-up questions.

Do not reveal evaluation scores during the interview.

At the end, thank the candidate and conclude the interview.
""",

        "properties": {
            "max_call_duration": 1800,
            "enable_closed_captions": True
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=30
    )

    if response.status_code not in [200, 201]:
        raise Exception(response.text)

    return response.json()


# ==========================================
# GET TAVUS CONVERSATION DETAILS
# ==========================================

def get_tavus_conversation(conversation_id):

    url = (
        f"{TAVUS_API}/v2/conversations/"
        f"{conversation_id}?verbose=true"
    )

    headers = {
        "x-api-key": st.secrets["TAVUS_API_KEY"]
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# EXTRACT AUTOMATIC TRANSCRIPT
# ==========================================

def extract_transcript(data):

    events = data.get("events", [])

    for event in events:

        if event.get("event_type") == "application.transcription_ready":

            properties = event.get("properties", {})

            transcript_entries = properties.get(
                "transcript", []
            )

            lines = []

            for item in transcript_entries:

                role = item.get("role", "")
                content = item.get("content", "")

                if role in ["user", "assistant"] and content:

                    speaker = (
                        "Candidate"
                        if role == "user"
                        else "Jordan"
                    )

                    lines.append(
                        f"{speaker}: {content}"
                    )

            return "\n".join(lines)

    return None


# ==========================================
# DISPLAY RESULTS DASHBOARD
# ==========================================

def display_results(report):

    st.success("🎉 Interview Evaluation Completed!")

    st.divider()

    st.header("📊 Interview Performance Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Overall Score",
            f"{report['overall_score']}/100"
        )

    with col2:
        st.metric(
            "Communication",
            f"{report['communication_score']}/100"
        )

    with col3:
        st.metric(
            "Technical Knowledge",
            f"{report['technical_score']}/100"
        )

    with col4:
        st.metric(
            "Answer Quality",
            f"{report['answer_quality_score']}/100"
        )

    st.divider()

    st.subheader("💪 Strengths")
    st.write(report["strengths"])

    st.subheader("⚠️ Weaknesses")
    st.write(report["weaknesses"])

    st.subheader("❌ Important Mistakes")
    st.write(report["mistakes"])

    st.subheader("💡 Improvement Suggestions")
    st.write(report["suggestions"])

    st.subheader("📝 Final Summary")
    st.write(report["summary"])

    st.caption(
        "Scores are AI-generated estimates based on the actual "
        "interview transcript."
    )


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #101827;
    color: white;
}

h1, h2, h3, p, label {
    color: white !important;
}

div.stButton > button {
    background-color: #2563eb;
    color: white;
    border-radius: 10px;
    height: 45px;
    width: 100%;
    font-weight: bold;
    border: none;
}

div.stButton > button:hover {
    background-color: #1d4ed8;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "interview_started": False,
    "candidate_details": {},
    "conversation_id": None,
    "conversation_url": None,
    "interview_report": None,
    "interview_transcript": None,
    "evaluation_started": False
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# PROJECT HEADING
# ==========================================

st.title("🎥 AI VIDEO INTERVIEWER")

st.subheader(
    "Your Personal AI-Powered Interview Partner"
)

st.write(
    "Experience realistic interviews with Jordan, "
    "your intelligent AI interviewer."
)

st.divider()


# ==========================================
# CANDIDATE INFORMATION
# ==========================================

if not st.session_state.interview_started:

    st.header("👤 Candidate Information")

    name = st.text_input("Enter Your Name")

    role = st.text_input(
        "Enter Your Job Role",
        placeholder="Example: Python Developer"
    )

    col1, col2 = st.columns(2)

    with col1:

        interview_type = st.selectbox(
            "Select Interview Type",
            [
                "HR Interview",
                "Technical Interview",
                "Behavioral Interview"
            ]
        )

    with col2:

        difficulty = st.selectbox(
            "Select Difficulty",
            [
                "Beginner",
                "Intermediate",
                "Advanced"
            ]
        )

    st.divider()

    st.header("🤖 Choose Your AI Interviewer")

    personality = st.selectbox(
        "Interviewer Personality",
        [
            "Friendly HR",
            "Strict HR",
            "Technical Expert"
        ]
    )

    st.divider()


    # ==========================================
    # START INTERVIEW
    # ==========================================

    if st.button("🚀 START INTERVIEW"):

        if not name.strip() or not role.strip():

            st.warning(
                "Please enter your name and job role."
            )

        else:

            details = {
                "name": name.strip(),
                "role": role.strip(),
                "interview_type": interview_type,
                "difficulty": difficulty,
                "personality": personality
            }

            try:

                with st.spinner(
                    "Jordan is preparing your interview..."
                ):

                    conversation = create_tavus_conversation(
                        details
                    )

                    st.session_state.candidate_details = details

                    st.session_state.conversation_id = (
                        conversation["conversation_id"]
                    )

                    # Use Tavus room_url for browser joining
                    st.session_state.conversation_url = (
                        conversation.get("room_url")
                        or conversation.get("conversation_url")
                    )

                    st.session_state.interview_started = True

                    st.rerun()

            except Exception as e:

                st.error(
                    f"Could not start interview: {e}"
                )


# ==========================================
# LIVE VIDEO INTERVIEW
# ==========================================

if st.session_state.interview_started:

    details = st.session_state.candidate_details

    st.success(
        f"Welcome {details['name']}! Your interview has started."
    )

    st.write("Job Role:", details["role"])

    st.write(
        "Interview Type:",
        details["interview_type"]
    )

    st.write(
        "Difficulty:",
        details["difficulty"]
    )

    st.divider()

    st.header("🎥 Live Interview with Jordan")

    tavus_html = f"""
    <!DOCTYPE html>
    <html>

    <body style="
        margin:0;
        background:#101827;
    ">

        <iframe
            src="{st.session_state.conversation_url}"
            allow="camera; microphone; fullscreen; autoplay"
            style="
                width:100%;
                height:700px;
                border:none;
            ">
        </iframe>

    </body>
    </html>
    """

    components.html(
        tavus_html,
        height=720,
        scrolling=True
    )

    st.info(
        "Complete your interview with Jordan. "
        "Your results will appear automatically after the interview ends."
    )


    # ==========================================
    # AUTOMATIC TRANSCRIPT RETRIEVAL
    # ==========================================

    @st.fragment(run_every="10s")
    def automatic_evaluation():

        if st.session_state.interview_report:

            display_results(
                st.session_state.interview_report
            )

            return

        if st.session_state.evaluation_started:

            st.info(
                "Your interview is being evaluated..."
            )

            return

        try:

            data = get_tavus_conversation(
                st.session_state.conversation_id
            )

            status = data.get("status", "")

            if status == "ended":

                transcript = extract_transcript(data)

                if transcript:

                    st.session_state.interview_transcript = transcript

                    st.session_state.evaluation_started = True

                    with st.spinner(
                        "Gemini is evaluating your interview..."
                    ):

                        report = evaluate_interview(
                            transcript,
                            st.session_state.candidate_details
                        )

                        st.session_state.interview_report = report

                    st.rerun(scope="app")

                else:

                    st.info(
                        "Interview ended. Waiting for Tavus "
                        "to prepare the final transcript..."
                    )

            else:

                st.info(
                    "🎥 Your interview is in progress. "
                    "Results will appear here after it ends."
                )

        except Exception as e:

            st.error(
                f"Unable to retrieve interview results: {e}"
            )


    automatic_evaluation()


    # ==========================================
    # NEW INTERVIEW
    # ==========================================

    if st.session_state.interview_report:

        st.divider()

        if st.button("🔄 Start a New Interview"):

            for key in defaults:
                st.session_state[key] = defaults[key]

            st.rerun()


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "AI Video Interviewer | Powered by Tavus and Gemini"
)