import streamlit as st
import requests
from textblob import TextBlob
import pandas as pd


OLLAMA_MODEL = "llama3:8b"


def analyze_sentiment(text):
    analysis = TextBlob(text)
    polarity = analysis.sentiment.polarity

    if polarity > 0.5:
        return "Very Positive", polarity
    elif 0.1 < polarity <= 0.5:
        return "Positive", polarity
    elif -0.1 <= polarity <= 0.1:
        return "Neutral", polarity
    elif -0.5 < polarity < -0.1:
        return "Negative", polarity
    else:
        return "Very Negative", polarity


def detect_crisis(text):
    crisis_keywords = [
        "suicide", "kill myself", "end my life",
        "want to die", "no reason to live",
        "hopeless", "worthless"
    ]
    text = text.lower()
    return any(word in text for word in crisis_keywords)


def generate_response(prompt):
    try:
        url = "http://localhost:11434/api/chat"

        sentiment, _ = analyze_sentiment(prompt)

        messages = [
            {
                "role": "system",
                "content": (
                    f"You are a compassionate mental health support assistant.\n"
                    f"The user's emotional state is: {sentiment}.\n\n"
                    "Always follow this structure:\n"
                    "1. Acknowledge the user's feelings clearly\n"
                    "2. Respond with empathy and understanding\n"
                    "3. Offer gentle, practical support\n\n"
                    "Adjust tone based on emotion:\n"
                    "- Negative → extra supportive\n"
                    "- Positive → encouraging\n"
                    "- Neutral → gently engaging\n\n"
                    "Keep responses natural, warm, and human-like."
                )
            }
        ]

        for sender, msg in st.session_state['messages'][-10:]:
            role = "user" if sender == "You" else "assistant"
            messages.append({"role": role, "content": msg})

        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "repeat_penalty": 1.2
            }
        }

        response = requests.post(url, json=payload)
        response_json = response.json()

        content = response_json.get("message", {}).get("content", None)

        if not content:
            return "I'm here with you. Could you tell me a bit more about what you're feeling?"

        return content.strip()

    except Exception as e:
        return f"Error: {str(e)}"


def provide_coping_strategy(sentiment):
    strategies = {
        "Very Positive": (
            "It’s great to hear you're feeling this positive. Take a moment to appreciate it and maybe share it with someone."
        ),
        "Positive": (
            "It sounds like things are going well. Try to stay connected to what's helping you feel this way."
        ),
        "Neutral": (
            "Feeling neutral is okay. Maybe try doing something small that you enjoy."
        ),
        "Negative": (
            "It seems like you're going through a tough moment. Try taking things slowly and give yourself space to breathe."
        ),
        "Very Negative": (
            "I'm really sorry you're feeling this way. You're not alone—consider reaching out to someone you trust."
        )
    }
    return strategies.get(sentiment, "I'm here with you—feel free to share more.")


def display_disclaimer():
    st.sidebar.markdown("## ⚠️ Data Privacy")
    st.sidebar.write(
        "This app does not store data permanently. Avoid sharing sensitive personal information."
    )


st.title("🧠 Pocket Therapist (Local AI)")

if 'messages' not in st.session_state:
    st.session_state['messages'] = []

if 'mood_tracker' not in st.session_state:
    st.session_state['mood_tracker'] = []


with st.form(key='chat_form'):
    user_message = st.text_input("You:")
    submit_button = st.form_submit_button("Send")


if submit_button:
    if not user_message.strip():
        st.warning("Please enter a message.")
        st.stop()

    st.session_state['messages'].append(("You", user_message))

    sentiment, polarity = analyze_sentiment(user_message)
    coping_strategy = provide_coping_strategy(sentiment)

    with st.spinner("Thinking..."):
        if detect_crisis(user_message):
            response = (
                "I'm really sorry that you're feeling this way. "
                "You don’t have to go through this alone. "
                "Please consider reaching out to someone you trust or a mental health professional."
            )
        else:
            response = generate_response(user_message)

    final_response = f"{response}\n\n💡 *{coping_strategy}*"

    st.session_state['messages'].append(("Bot", final_response))
    st.session_state['mood_tracker'].append((user_message, sentiment, polarity))


for sender, message in st.session_state['messages']:
    if sender == "You":
        st.markdown(f"**🧑 You:** {message}")
    else:
        st.markdown(f"**🤖 Therapist:** {message}")


if st.session_state['mood_tracker']:
    mood_data = pd.DataFrame(
        st.session_state['mood_tracker'],
        columns=["Message", "Sentiment", "Polarity"]
    )

    st.line_chart(mood_data['Polarity'])

    avg_mood = mood_data['Polarity'].mean()

    if avg_mood > 0.2:
        st.success("Overall Mood Trend: Positive 📈")
    elif avg_mood < -0.2:
        st.error("Overall Mood Trend: Negative 📉")
    else:
        st.info("Overall Mood Trend: Neutral ➖")


st.sidebar.title("Resources")
st.sidebar.write("If you need immediate help:")
st.sidebar.write("📞 9152987821")
st.sidebar.write("📩 Text 'HELLO' to 741741")

if st.sidebar.button("Reset Chat"):
    st.session_state['messages'] = []
    st.session_state['mood_tracker'] = []


display_disclaimer()