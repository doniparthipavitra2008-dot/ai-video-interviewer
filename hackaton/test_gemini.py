import streamlit as st
from google import genai

st.title("Gemini API Connection Test")

try:
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Say: Gemini connection successful!"
    )

    st.success("Gemini API Connected Successfully!")
    st.write(response.text)

except Exception as e:
    st.error(f"Connection failed: {e}")