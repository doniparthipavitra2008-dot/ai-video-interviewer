import streamlit as st
import requests

st.title("Tavus API Connection Test")

try:
    API_KEY = st.secrets["TAVUS_API_KEY"]

    url ="https://tavusapi.com/v2/conversations/c445f6236522d4ae?verbose=true"

    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json"
    }

    response = requests.get(url, headers=headers)

    st.write("Status Code:", response.status_code)
    st.json(response.json())

except Exception as e:
    st.error(str(e))