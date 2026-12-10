import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

# Load environment variables from .env file
load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq API")

# Sidebar for API key and quiz settings
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        help="Get a free API key at console.groq.com",
    )
    model = st.selectbox(
        "Free Model",
        options=[
            "openai/gpt-oss-20b",
            "openai/gpt-oss-120b",
            "qwen/qwen3.8-27b",
        ],
        index=0,
    )
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)

# Initialize session state
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False


def generate_quiz(topic: str, difficulty: str, num_questions: int, api_key: str, model: str):
    client = Groq(api_key=api_key)

    prompt = f"""
    Generate a {difficulty} level multiple-choice quiz about "{topic}" with {num_questions} questions.
    Return ONLY a valid JSON object with this exact structure:
    {{
        "questions": [
            {{
                "question": "Question text here?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "answer": "Exact text of the correct option",
                "explanation": "Brief explanation of why this answer is correct."
            }}
        ]
    }}
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful quiz generator. Always respond with valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
    )

    content = response.choices[0].message.content
    return json.loads(content)["questions"]


# Main UI: Topic input
topic = st.text_input("Enter a quiz topic", placeholder="e.g., Python Basics, Operating Systems, World History")

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar (or set GROQ_API_KEY in a .env file).")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                st.session_state.quiz_data = generate_quiz(
                    topic, difficulty, num_questions, api_key, model
                )
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# Display the quiz if generated
if st.session_state.quiz_data:
    st.divider()
    with st.form("quiz_form"):
        user_answers = {}
        for i, q in enumerate(st.session_state.quiz_data):
            st.subheader(f"Q{i + 1}: {q['question']}")
            user_answers[i] = st.radio(
                "Choose an answer:",
                q["options"],
                key=f"q_{i}",
                index=None,
                label_visibility="collapsed",
            )
            st.write("")

        submitted = st.form_submit_button("Submit Answers", type="primary")
        if submitted:
            st.session_state.submitted = True

    # Show results after submission
    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("Results")
        for i, q in enumerate(st.session_state.quiz_data):
            selected = st.session_state.get(f"q_{i}")
            correct = q["answer"]
            if selected == correct:
                score += 1
                st.success(f"**Q{i + 1}: Correct!** ({correct})")
            else:
                st.error(f"**Q{i + 1}: Incorrect.** You selected: `{selected}` | Correct answer: **{correct}**")
            st.info(f"💡 {q['explanation']}")

        st.metric("Final Score", f"{score} / {len(st.session_state.quiz_data)}")