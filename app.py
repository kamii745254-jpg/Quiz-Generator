import json
import os
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")

# --- Sidebar Configuration ---
st.sidebar.header("⚙️ API & Model Settings")
api_key = st.sidebar.text_input(
    "Groq API Key (Free at console.groq.com)",
    value=os.getenv("GROQ_API_KEY", ""),
    type="password",
)

model_name = st.sidebar.selectbox(
    "Free AI Model",
    options=[
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
    ],
    index=0,
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Get a free API key from [Groq Console](https://console.groq.com/keys). "
    "No credit card required."
)

# --- Session State Initialization ---
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False
if "user_answers" not in st.session_state:
    st.session_state.user_answers = {}


def generate_quiz(topic: str, num_questions: int, difficulty: str, key: str, model: str):
    """Calls Groq's OpenAI-compatible API and returns parsed JSON quiz questions."""
    client = OpenAI(
        api_key=key,
        base_url="https://api.groq.com/openai/v1",
    )

    system_prompt = (
        "You are an expert educator and quiz creator. "
        "Generate multiple-choice questions strictly in valid JSON format. "
        "Return a JSON object with a single key 'questions', containing a list of objects. "
        "Each object must have:\n"
        "- 'question': string\n"
        "- 'options': list of exactly 4 strings\n"
        "- 'answer': string (must match one of the 4 options verbatim)\n"
        "- 'explanation': short string explaining why the answer is correct"
    )

    user_prompt = (
        f"Create {num_questions} {difficulty}-level multiple-choice questions "
        f"about the following topic or study notes:\n\n{topic}"
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.5,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    parsed = json.loads(content)
    return parsed.get("questions", [])


# --- Main UI ---
st.title("🧠 AI Quiz Generator")
st.write("Enter any topic or paste study material to generate an interactive MCQ quiz.")

with st.form("quiz_setup_form"):
    topic_input = st.text_area(
        "Topic or Study Notes",
        placeholder="e.g., Object-Oriented Programming in Dart, Operating Systems Deadlocks, or paste a paragraph...",
        height=120,
    )
    col1, col2 = st.columns(2)
    with col1:
        num_q = st.slider("Number of Questions", min_value=3, max_value=15, value=5)
    with col2:
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

    generate_btn = st.form_submit_button("Generate Quiz 🚀", use_container_width=True)

if generate_btn:
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")
    elif not topic_input.strip():
        st.warning("Please enter a topic or study notes first.")
    else:
        with st.spinner("Generating questions..."):
            try:
                questions = generate_quiz(
                    topic=topic_input.strip(),
                    num_questions=num_q,
                    difficulty=difficulty,
                    key=api_key,
                    model=model_name,
                )
                if not questions:
                    st.error("Model returned an empty quiz. Please try again.")
                else:
                    st.session_state.quiz_data = questions
                    st.session_state.submitted = False
                    st.session_state.user_answers = {}
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# --- Render Interactive Quiz ---
if st.session_state.quiz_data:
    st.markdown("---")
    st.subheader("📝 Your Quiz")

    with st.form("quiz_attempt_form"):
        for idx, q in enumerate(st.session_state.quiz_data):
            st.markdown(f"**Q{idx + 1}. {q['question']}**")
            st.session_state.user_answers[idx] = st.radio(
                label=f"Select an option for Q{idx + 1}",
                options=q["options"],
                index=None,
                key=f"q_radio_{idx}",
                label_visibility="collapsed",
            )
            st.write("")

        submit_quiz = st.form_submit_button("Submit Answers ✅", use_container_width=True)
        if submit_quiz:
            st.session_state.submitted = True

# --- Score & Explanations ---
if st.session_state.quiz_data and st.session_state.submitted:
    questions = st.session_state.quiz_data
    score = 0

    st.markdown("---")
    st.subheader("📊 Results & Explanations")

    for idx, q in enumerate(questions):
        user_choice = st.session_state.user_answers.get(idx)
        correct_ans = q["answer"]

        if user_choice == correct_ans:
            score += 1
            st.success(f"**Q{idx + 1}: Correct!** ({correct_ans})")
        else:
            st.error(
                f"**Q{idx + 1}: Incorrect.** Your answer: `{user_choice or 'Not answered'}` | "
                f"Correct answer: **{correct_ans}**"
            )
        st.caption(f"💡 Explanation: {q.get('explanation', '')}")

    percentage = round((score / len(questions)) * 100, 1)
    st.metric(label="Final Score", value=f"{score} / {len(questions)}", delta=f"{percentage}%")
