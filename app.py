"""Streamlit dashboard for the Jarvis assistant."""

from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Literal, TypedDict, cast

import streamlit as st
from streamlit.typing import UploadedFile

from jarvis_brain import OLLAMA_MODEL, ask_ollama
from jarvis_sound import create_model, load_dependencies, speak, transcribe_audio


SYSTEM_PROMPT = "You are Jarvis, a helpful voice assistant. Answer clearly and briefly."
VOICE_MODULES = {
    "Wake-word detection": "openwakeword",
    "Speech recognition": "faster_whisper",
    "Microphone input": "sounddevice",
    "Text-to-speech": "pyttsx3",
}
SUGGESTIONS = {
    ":material/lightbulb: Brainstorm an idea": "Help me brainstorm a useful weekend project.",
    ":material/code: Explain a concept": "Explain how a local language model works.",
    ":material/checklist: Plan my day": "Help me make a focused plan for today.",
}


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


@st.cache_resource
def load_whisper_model() -> Any:
    _, _, whisper_model_class, _ = load_dependencies()
    return create_model(whisper_model_class)


@st.cache_resource
def load_tts_module() -> Any:
    _, _, _, tts_module = load_dependencies(include_tts=True)
    return tts_module


def transcribe_voice(audio: UploadedFile) -> str:
    model = load_whisper_model()
    with TemporaryDirectory(prefix="jarvis-voice-") as temp_dir:
        audio_path = Path(temp_dir) / "voice_input.wav"
        audio_path.write_bytes(audio.getvalue())
        return transcribe_audio(model, str(audio_path))


@st.cache_data(ttl=20, show_spinner=False)
def check_ollama() -> tuple[bool, list[str], str]:
    try:
        import ollama
    except ImportError:
        return False, [], "Ollama's Python package is not installed."

    try:
        response: Any = ollama.list()
    except Exception as exc:
        return False, [], f"Could not connect to Ollama: {exc}"

    models = sorted(
        {
            model_name
            for model in response.models
            if (model_name := model.model) is not None
        }
    )
    return True, models, ""


def available_voice_modules() -> list[str]:
    available: list[str] = []
    for label, module_name in VOICE_MODULES.items():
        try:
            if find_spec(module_name) is not None:
                available.append(label)
        except (ImportError, ValueError):
            continue
    return available


def main() -> None:
    st.set_page_config(
        page_title="Jarvis | Assistant dashboard",
        page_icon=":material/auto_awesome:",
        layout="wide",
    )

    if "conversation" not in st.session_state:
        st.session_state.conversation = []
    conversation = cast(list[ChatMessage], st.session_state["conversation"])

    with st.sidebar:
        st.title(":material/auto_awesome: Jarvis")
        st.caption("Personal assistant · local AI")
        st.divider()
        st.subheader("System status")

        connected, models, ollama_error = check_ollama()
        model_ready = OLLAMA_MODEL in models
        if connected and model_ready:
            st.success("Ollama is online", icon=":material/check_circle:")
        elif connected:
            st.warning("Ollama is online; model not found", icon=":material/warning:")
        else:
            st.error("Ollama is offline", icon=":material/cancel:")

        if ollama_error:
            st.caption(ollama_error)
        st.caption(f"Configured model: `{OLLAMA_MODEL}`")

        if st.button("Refresh status", icon=":material/refresh:", width="stretch"):
            check_ollama.clear()
            st.rerun()

        st.divider()
        if st.button("Clear conversation", icon=":material/delete_sweep:", width="stretch"):
            conversation.clear()
            st.rerun()

        st.divider()
        st.caption("Voice assistant components")
        voice_modules = available_voice_modules()
        for component in VOICE_MODULES:
            if component in voice_modules:
                st.markdown(f":green[:material/check_circle: {component}]")
            else:
                st.markdown(f":orange[:material/error: {component}]")

    st.title("Your Jarvis dashboard")
    st.write("A local-first assistant for quick answers, ideas, and everyday tasks.")
    st.info(
        "Local setup: run this dashboard on the same PC as Ollama. "
        "Streamlit Cloud runs remotely and cannot access your laptop's Ollama, "
        "microphone, speakers, or desktop apps."
    )
    prompt: str | None = None
    voice_prompt = False

    voice_modules = available_voice_modules()
    with st.container(horizontal=True):
        st.metric(
            "Ollama service",
            "Online" if connected else "Offline",
            border=True,
        )
        st.metric(
            "Model",
            "Ready" if model_ready else "Unavailable",
            border=True,
        )
        st.metric(
            "Voice components",
            f"{len(voice_modules)} / {len(VOICE_MODULES)} installed",
            border=True,
        )
        st.metric(
            "Messages",
            len(conversation),
            border=True,
        )

    chat_column, overview_column = st.columns([1.8, 1], gap="large")
    with chat_column:
        st.subheader("Chat with Jarvis")
        if not conversation:
            st.write("Start a conversation or choose a prompt to get going.")
            selected = st.pills(
                "Try asking",
                list(SUGGESTIONS),
                label_visibility="collapsed",
                key="suggestions",
            )
            prompt = SUGGESTIONS.get(selected) if selected else None
        else:
            prompt = None

        for message in conversation:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        submission = st.chat_input(
            "Message Jarvis or record a voice prompt...",
            accept_audio=True,
        )
        if submission and submission.text:
            prompt = submission.text.strip()
        elif submission and submission.audio:
            voice_prompt = True
            with st.spinner("Transcribing your voice..."):
                try:
                    prompt = transcribe_voice(submission.audio)
                except RuntimeError as exc:
                    st.error(str(exc))
            if prompt == "":
                st.info("I couldn't hear that clearly. Please try again.")

    with overview_column:
        with st.container(border=True):
            st.subheader("Assistant overview")
            st.write("**AI provider**")
            st.write("Ollama · running locally")
            st.write("**Current model**")
            st.code(OLLAMA_MODEL, language=None)
            st.write("**Voice mode**")
            if len(voice_modules) == len(VOICE_MODULES):
                st.write("All voice components are installed.")
            else:
                st.write(
                    f"{len(voice_modules)} of {len(VOICE_MODULES)} voice "
                    "components are installed."
                )
                st.caption(
                    "Say “Hey Jarvis” for the background listener, or use the "
                    "microphone button in chat for a recorded voice prompt."
                )

        with st.container(border=True):
            st.subheader("Available models")
            if models:
                for model_name in models:
                    st.markdown(f"- `{model_name}`")
            elif connected:
                st.caption("No Ollama models are installed yet.")
            else:
                st.caption("Start Ollama to see your installed models.")

        with st.container(border=True):
            st.subheader("Voice actions")
            st.markdown(
                "- Open an installed app by its exact Start Menu name\n"
                "- Open a secure HTTPS website\n"
                "- Search YouTube Music for a song\n"
                "- Control volume and media playback\n"
                "- Ask Jarvis questions using the local model"
            )
            st.caption(
                "For songs, select a search result to start playback. Jarvis "
                "does not execute arbitrary terminal commands or change files "
                "or system settings."
            )

    if prompt:
        conversation.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar=":material/auto_awesome:"):
            if not connected or not model_ready:
                st.error(
                    f"Jarvis needs Ollama running with `{OLLAMA_MODEL}` installed "
                    "before it can reply."
                )
            else:
                history: list[dict[str, str]] = [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    *[
                        {"role": message["role"], "content": message["content"]}
                        for message in conversation[:-1]
                    ],
                ]
                with st.spinner("Jarvis is thinking..."):
                    try:
                        import ollama

                        reply = ask_ollama(ollama, prompt, history)
                    except (ImportError, RuntimeError) as exc:
                        st.error(str(exc))
                    else:
                        st.markdown(reply)
                        conversation.append(
                            {"role": "assistant", "content": reply}
                        )
                        if voice_prompt:
                            try:
                                speak(load_tts_module(), reply)
                            except RuntimeError as exc:
                                st.warning(
                                    f"Jarvis replied, but speech output failed: {exc}"
                                )


if __name__ == "__main__":
    main()
