import os
from dotenv import load_dotenv
import streamlit as st

load_dotenv()

def get_secret(key: str) -> str:
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    value = os.getenv(key)
    if not value:
       raise RuntimeError(f"Missing required secret: {key}")
    return value
