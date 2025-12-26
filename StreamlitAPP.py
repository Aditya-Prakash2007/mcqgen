import os
import json
import pandas as pd
from dotenv import load_dotenv
import streamlit as st
from langchain_community.callbacks import get_openai_callback

from src.mcqgenerator.utils import read_file, get_table_data
from src.mcqgenerator.MCQGenerator import generate_evaluate_chain

load_dotenv()

# Load response template
with open(r"C:\Users\adity\mcqgen\response.json", "r") as file:
    Response_JSON = json.load(file)

st.title("MCQs Creator Application with LangChain")

# ================= FORM =================
with st.form("user_inputs"):
    uploaded_file = st.file_uploader("Upload a PDF or TXT file")
    mcq_count = st.number_input("No. of MCQs", min_value=3, max_value=50, step=1)
    subject = st.text_input("Insert Subject", max_chars=20)
    tone = st.text_input(
        "Complexity Level of Question",
        max_chars=20,
        placeholder="simple"
    )

    button = st.form_submit_button("Create MCQs")

# ================= LOGIC =================
if button:
    if not uploaded_file:
        st.error("Please upload a file")
        st.stop()

    if not subject or not tone:
        st.error("Please fill all fields")
        st.stop()

    with st.spinner("Loading..."):
        try:
            text = read_file(uploaded_file)

            with get_openai_callback() as cb:
                response = generate_evaluate_chain({
                    "text": text,
                    "number": mcq_count,
                    "subject": subject,
                    "tone": tone,
                    "response_json": json.dumps(Response_JSON)
                })

        except Exception as e:
            st.exception(e)
            st.stop()

        # ================= OUTPUT =================
        if isinstance(response, dict):
            quiz_msg = response.get("quiz")

            if quiz_msg is None:
                st.error("Quiz not found in response")
                st.stop()

            # ===== Extract text from AIMessage =====
            quiz_text = getattr(quiz_msg, "content", None)
            if quiz_text is None:
                st.error("Quiz content is missing")
                st.stop()

            # ===== Parse JSON safely =====
            try:
                quiz_dict = json.loads(quiz_text)
                # Some APIs return double-encoded JSON
                if isinstance(quiz_dict, str):
                    quiz_dict = json.loads(quiz_dict)
            except json.JSONDecodeError as e:
                st.error(f"Failed to parse quiz JSON: {e}")
                st.stop()

            # ================= PRINT JSON / DICTIONARY =================
            st.subheader("Quiz in Dictionary / JSON form")
            st.json(quiz_dict)  # Streamlit nicely formats the dictionary/JSON

            # Optional: Also show table if you want
            table_data = get_table_data(json.dumps(quiz_dict))
            if table_data:
                st.subheader("Quiz in Table form")
                df = pd.DataFrame(table_data)
                df.index += 1
                st.table(df)

            # Review area
            st.text_area(
                label="Review",
                value=response.get("review", ""),
                height=150
            )
        else:
            st.write(response)
