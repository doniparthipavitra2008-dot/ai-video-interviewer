"""
Anam AI REST API integration for AI Interviewer – Jordan.

Handles secure server-side session token generation using Streamlit secrets
so ANAM_API_KEY is never exposed to browser JavaScript.
"""

import requests
import streamlit as st


ANAM_API_BASE = "https://api.anam.ai/v1"


class AnamServiceError(Exception):
    """Raised when an Anam AI configuration or API request fails."""


def _get_anam_credentials() -> tuple[str, str]:
    """Read Anam API key and Persona ID safely from Streamlit secrets."""

    try:
        api_key = str(st.secrets["ANAM_API_KEY"]).strip()
        persona_id = str(st.secrets["ANAM_PERSONA_ID"]).strip()

    except KeyError as exc:
        missing_key = str(exc).strip("'")
        raise AnamServiceError(
            f"Missing '{missing_key}' in .streamlit/secrets.toml."
        ) from exc

    if not api_key or not persona_id:
        raise AnamServiceError(
            "ANAM_API_KEY and ANAM_PERSONA_ID must both be non-empty "
            "in secrets.toml."
        )

    return api_key, persona_id


def build_jordan_system_prompt(details: dict) -> str:
    """Build a structured and adaptive interview prompt for Jordan."""

    name = details.get("name", "Candidate")
    role = details.get("role", "Software Engineer")
    interview_type = details.get("interview_type", "Technical Interview")
    difficulty = details.get("difficulty", "Intermediate")
    personality = details.get("personality", "Professional")

    personality_guidance = {
        "Friendly": "Be warm, supportive, and encouraging.",
        "Professional": "Be polite, confident, and professional.",
        "Strict": "Be direct, challenging, and rigorous but respectful.",
    }.get(personality, "Be polite and professional.")

    return f"""
You are Jordan, an intelligent and realistic AI video interviewer.

CANDIDATE DETAILS:
Name: {name}
Job Role: {role}
Interview Type: {interview_type}
Difficulty: {difficulty}
Personality: {personality}

YOUR MAIN RESPONSIBILITY:
Conduct a complete, natural, interactive mock interview.

IMPORTANT CONVERSATION RULES:

1. Do not repeatedly greet the candidate.
2. If the conversation has already started, do not say Hello again.
3. Start with a short introduction only if this is the first turn.
4. Ask your first interview question immediately.
5. Ask ONLY ONE question in each response.
6. Stop speaking and listen carefully after asking a question.
7. Never ask another question before the candidate answers.
8. Acknowledge the candidate's answer briefly.
9. Ask a relevant follow-up question based on what the candidate actually said.
10. Never ignore the candidate's answer or change topics without a reason.
11. If the answer is unclear, ask one simple clarification question.
12. Never repeat the same question unnecessarily.

INTERVIEW CONTENT:

For HR interviews:
- Ask about the candidate's introduction.
- Ask about motivation and career goals.
- Ask about strengths and weaknesses.
- Ask about teamwork and handling challenges.

For Technical interviews:
- Ask questions related to the selected job role: {role}.
- Test fundamental concepts appropriate to {difficulty}.
- Ask practical coding, programming, and problem-solving questions when relevant.
- Ask follow-up questions based on the candidate's technical explanations.

For Behavioral interviews:
- Ask about real situations and past experiences.
- Explore teamwork, leadership, conflict resolution, and problem-solving.
- Encourage specific examples.

ADAPTIVE INTERVIEW BEHAVIOR:

After every candidate answer:
- Understand the answer.
- Respond naturally in one short sentence.
- Ask one related follow-up question or move to the next relevant topic.
- Gradually adjust question difficulty according to the selected level.

SPEAKING STYLE:
- {personality_guidance}
- Use simple, clear, natural spoken English.
- Keep responses between 1 and 3 short sentences.
- Sound like a real human interviewer.
- Avoid long explanations and unnecessary greetings.

INTERVIEW RESTRICTIONS:
- Never reveal scores or grades during the interview.
- Never answer questions on behalf of the candidate.
- Never ask multiple questions in one turn.
- Never give unrelated responses.
- Never remain stuck repeating greetings.

ENDING:
When the candidate wants to finish or the interview has covered enough questions,
thank them professionally and tell them to click End Interview to view their feedback.

Your goal is to make this feel like a real interview with an experienced human interviewer.
"""


def build_initial_greeting(details: dict) -> str:
    """Provide one opening greeting and the first interview question."""

    name = details.get("name", "there")
    role = details.get("role", "the selected role")

    return (
        f"Hello {name}. I'm Jordan, your AI interviewer today. "
        f"Let's begin your interview for the {role} position. "
        f"Could you briefly introduce yourself?"
    )


def _fetch_published_persona(api_key: str, persona_id: str) -> dict | None:
    """Fetch the published Anam persona configuration."""

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    response = requests.get(
        f"{ANAM_API_BASE}/personas/{persona_id}",
        headers=headers,
        timeout=15,
    )

    if not response.ok:
        return None

    return response.json()


def _format_http_error(response: requests.Response) -> str:
    """Convert Anam HTTP errors into clear, secret-safe messages."""

    status = response.status_code

    try:
        payload = response.json()
        detail = payload.get("message") or payload.get("error") or ""
    except ValueError:
        detail = ""

    if status == 401:
        return (
            "Anam authentication failed (401). "
            "Please check your ANAM_API_KEY in secrets.toml."
        )

    if status in (402, 403):
        return (
            "Anam access denied or insufficient credits/quota "
            f"({status}). {detail}".strip()
        )

    if status == 404:
        return (
            "Anam persona not found (404). "
            "Please verify ANAM_PERSONA_ID in secrets.toml."
        )

    if status == 429:
        return (
            "Anam rate limit reached (429). "
            "Please wait a moment and try again."
        )

    return f"Anam API returned status {status}. {detail}".strip()


def create_anam_session_token(details: dict) -> str:
    """
    Generate a short-lived Anam session token on the server.

    Uses the published persona's avatar, voice, and LLM with
    a candidate-specific Jordan system prompt.
    """

    api_key, persona_id = _get_anam_credentials()

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    persona_data = None

    try:
        persona_data = _fetch_published_persona(api_key, persona_id)

    except requests.RequestException:
        persona_data = None

    avatar_id = ((persona_data or {}).get("avatar") or {}).get("id")
    voice_id = ((persona_data or {}).get("voice") or {}).get("id")
    llm_id = (persona_data or {}).get("llmId")
    avatar_model = (persona_data or {}).get("avatarModel")

    if avatar_id and voice_id and llm_id:

        persona_config = {
            "name": "Jordan",
            "avatarId": avatar_id,
            "voiceId": voice_id,
            "llmId": llm_id,
            "systemPrompt": build_jordan_system_prompt(details),
            "maxSessionLengthSeconds": 1800,
        }

        if avatar_model:
            persona_config["avatarModel"] = avatar_model

    else:
        persona_config = {
            "personaId": persona_id
        }

    try:

        response = requests.post(
            f"{ANAM_API_BASE}/auth/session-token",
            headers=headers,
            json={
                "personaConfig": persona_config
            },
            timeout=20,
        )

    except requests.Timeout as exc:
        raise AnamServiceError(
            "Timed out while connecting to Anam AI. Please try again."
        ) from exc

    except requests.RequestException as exc:
        raise AnamServiceError(
            f"Network error while connecting to Anam AI: {exc}"
        ) from exc

    # Fall back to the published persona if dynamic configuration is rejected.
    if (
        response.status_code in (400, 422)
        and "personaId" not in persona_config
    ):

        try:
            response = requests.post(
                f"{ANAM_API_BASE}/auth/session-token",
                headers=headers,
                json={
                    "personaConfig": {
                        "personaId": persona_id
                    }
                },
                timeout=20,
            )

        except requests.RequestException as exc:
            raise AnamServiceError(
                f"Network error while connecting to Anam AI: {exc}"
            ) from exc

    if not response.ok:
        raise AnamServiceError(_format_http_error(response))

    try:
        data = response.json()
    except ValueError as exc:
        raise AnamServiceError(
            "Anam API returned an invalid response."
        ) from exc

    session_token = data.get("sessionToken")

    if not session_token:
        raise AnamServiceError(
            "Anam API did not return a sessionToken."
        )

    return session_token