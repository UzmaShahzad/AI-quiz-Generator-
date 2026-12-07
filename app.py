import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL_NAME = "openai/gpt-oss-120b"

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption(f"Powered by Groq • Model: `{MODEL_NAME}`")

with st.sidebar:
    st.header("Configuration")
    api_key = os.getenv("GROQ_API_KEY") or st.text_input(
        "Groq API Key",
        type="password",
        help="Get an API key at console.groq.com",
    )
    st.text_input("Model", value=MODEL_NAME, disabled=True)
    num_questions = st.slider("Number of Questions", min_value=2, max_value=10, value=5)
    difficulty = st.select_slider(
        "Difficulty",
        options=["Easy", "Medium", "Hard"],
        value="Medium",
    )
    reasoning_effort = st.selectbox(
        "Reasoning Effort",
        options=["low", "medium", "high"],
        index=0,
        help="Lower effort is faster for straightforward quizzes; higher effort helps on harder multi-step questions.",
    )

topic = st.text_input(
    "Enter a quiz topic",
    placeholder="e.g., Python decorators, World War II, Solar System",
)

if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False


def generate_quiz(
    client: Groq,
    quiz_topic: str,
    count: int,
    level: str,
    effort: str,
) -> list[dict]:
    prompt = f"""
Create a {count}-question multiple-choice quiz on "{quiz_topic}" at the "{level}" difficulty level.
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text here?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Brief explanation of why this answer is correct."
    }}
  ]
}}
Rules:
- Each question must have exactly 4 options.
- "answer" must match one of the strings in "options" verbatim.
"""
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a precise quiz generator that outputs strict JSON."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.6,
        reasoning_effort=effort,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    parsed = json.loads(content)
    return parsed.get("questions", [])


if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your GROQ_API_KEY in the sidebar or a .env file.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                groq_client = Groq(api_key=api_key)
                questions = generate_quiz(
                    groq_client,
                    topic.strip(),
                    num_questions,
                    difficulty,
                    reasoning_effort,
                )
                if not questions:
                    st.error("No questions were returned. Try another topic or click Generate Quiz again.")
                else:
                    st.session_state.quiz_data = questions
                    st.session_state.submitted = False
            except Exception as exc:
                st.error(f"Failed to generate quiz: {exc}")

if st.session_state.quiz_data:
    user_answers = {}
    for idx, item in enumerate(st.session_state.quiz_data):
        st.subheader(f"Q{idx + 1}. {item['question']}")
        user_answers[idx] = st.radio(
            "Choose an option:",
            options=item["options"],
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Answers"):
        st.session_state.submitted = True

    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("Results")
        for idx, item in enumerate(st.session_state.quiz_data):
            chosen = user_answers.get(idx)
            correct = item["answer"]
            if chosen == correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {chosen or 'None'} | Correct answer: {correct}")
            if item.get("explanation"):
                st.caption(item["explanation"])

        st.metric("Final Score", f"{score} / {len(st.session_state.quiz_data)}")
