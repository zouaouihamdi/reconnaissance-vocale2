import time
import streamlit as st
import speech_recognition as sr

st.set_page_config(page_title="Speech Recognition App", layout="centered")
st.title("Speech Recognition App")

st.markdown("""
### How to use
1. Select an engine and language.
2. Click **Start** to begin listening in the background.
3. Use **Pause/Resume** to control recognition.
4. Click **Stop** to end the session.
5. Download the transcript as a .txt file.
""")

if "running" not in st.session_state:
    st.session_state.running = False
if "paused" not in st.session_state:
    st.session_state.paused = False
if "stopper" not in st.session_state:
    st.session_state.stopper = None
if "transcript" not in st.session_state:
    st.session_state.transcript = ""

engine = st.selectbox(
    "Recognition engine",
    ["Google (online)", "Sphinx (offline)", "Wit.ai (API key)", "Azure (API key)", "IBM (API key)"]
)

language = st.selectbox(
    "Spoken language",
    ["en-US", "fr-FR", "ar-MA", "ar-SA", "es-ES", "de-DE"]
)

api_key = None
if "API key" in engine:
    api_key = st.text_input("API key", type="password")

recognizer = sr.Recognizer()

def transcribe_with_engine(audio):
    try:
        if engine == "Google (online)":
            return recognizer.recognize_google(audio, language=language)
        if engine == "Sphinx (offline)":
            return recognizer.recognize_sphinx(audio)
        if engine == "Wit.ai (API key)":
            if not api_key:
                raise ValueError("Missing API key for Wit.ai.")
            return recognizer.recognize_wit(audio, key=api_key)
        if engine == "Azure (API key)":
            if not api_key:
                raise ValueError("Missing API key for Azure.")
            return recognizer.recognize_azure(audio, key=api_key, language=language)
        if engine == "IBM (API key)":
            if not api_key:
                raise ValueError("Missing API key for IBM.")
            return recognizer.recognize_ibm(audio, username="apikey", password=api_key, language=language)
        raise ValueError("Unknown engine.")
    except sr.UnknownValueError:
        raise RuntimeError("I couldn't understand the audio. Please speak clearly and try again.")
    except sr.RequestError:
        raise RuntimeError("The recognition service is unavailable or the network request failed.")
    except ValueError as e:
        raise RuntimeError(str(e))
    except Exception:
        raise RuntimeError("Unexpected error occurred during transcription.")

status_col1, status_col2 = st.columns(2)
with status_col1:
    st.write("Running:", "✅" if st.session_state.running else "❌")
with status_col2:
    st.write("Paused:", "⏸️" if st.session_state.paused else "▶️")

controls = st.columns(4)

def start_listening():
    if st.session_state.running:
        return
    st.session_state.paused = False
    st.session_state.running = True

    try:
        mic = sr.Microphone()
    except OSError:
        st.session_state.running = False
        raise RuntimeError("Microphone not found or not accessible.")

    def callback(rec, audio):
        if st.session_state.paused:
            return
        try:
            text = transcribe_with_engine(audio)
            if text.strip():
                st.session_state.transcript += text.strip() + "\n"
        except RuntimeError as e:
            st.session_state.transcript += f"[Error] {str(e)}\n"

    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)

    st.session_state.stopper = recognizer.listen_in_background(mic, callback, phrase_time_limit=6)

def stop_listening():
    if st.session_state.stopper is not None:
        st.session_state.stopper(wait_for_stop=False)
    st.session_state.stopper = None
    st.session_state.running = False
    st.session_state.paused = False

with controls[0]:
    if st.button("Start", use_container_width=True):
        try:
            start_listening()
            st.success("Listening started.")
        except RuntimeError as e:
            st.error(str(e))

with controls[1]:
    if st.button("Pause", use_container_width=True, disabled=not st.session_state.running):
        st.session_state.paused = True
        st.info("Paused.")

with controls[2]:
    if st.button("Resume", use_container_width=True, disabled=not st.session_state.running):
        st.session_state.paused = False
        st.success("Resumed.")

with controls[3]:
    if st.button("Stop", use_container_width=True):
        stop_listening()
        st.warning("Stopped.")

st.subheader("Transcript")
st.text_area("",
             value=st.session_state.transcript,
             height=220)

st.download_button(
    label="Download transcript (.txt)",
    data=st.session_state.transcript.encode("utf-8"),
    file_name="transcript.txt",
    mime="text/plain",
    use_container_width=True
)