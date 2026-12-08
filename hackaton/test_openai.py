import streamlit as st
from openai import OpenAI

client = OpenAI(
    api_key=st.secrets["OPENAI_API_KEY"]
)

response = client.responses.create(
    model="gpt-6.2-astra",
    input="Say: OpenAI connection successful!"
)

print(response.output_text)