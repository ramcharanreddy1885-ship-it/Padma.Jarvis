"""Continuous voice assistant using openWakeWord, Whisper, and local Ollama."""

import sys
from typing import Any, cast

from jarvis_sound import (
    create_model,
    load_dependencies,
    record_audio,
    report_error,
    transcribe_audio,
)
from jarvis_actions import execute_voice_action


SAMPLE_RATE = 16000
CHUNK_SIZE = 1280
WAKE_THRESHOLD = 0.30
MIN_AUDIO_LEVEL = 0.05
COMMAND_SECONDS = 5
OLLAMA_MODEL = "llama3.2:latest"
EXIT_COMMANDS = {
    "stop",
    "quit",
    "exit",
    "goodbye",
    "stop listening",
    "quit jarvis",
    "exit jarvis",
    "goodbye jarvis",
}


def load_wake_model() -> Any:
    try:
        from openwakeword.model import Model  # type: ignore[reportMissingTypeStubs]
        from openwakeword.utils import download_models  # type: ignore[reportMissingTypeStubs]

        download_models(model_names=["hey_jarvis"])
        return Model(
            wakeword_models=["hey_jarvis"],
            inference_framework="onnx",
        )
    except Exception as exc:
        raise RuntimeError(f"Could not load the Hey Jarvis model: {exc}") from exc


def load_ollama() -> Any:
    try:
        import ollama
    except ImportError as exc:
        raise RuntimeError(
            "The Ollama Python package is missing. Install it with "
            "'python -m pip install ollama'."
        ) from exc

    try:
        installed_models = {
            model_name
            for model in ollama.list().models
            if (model_name := model.model) is not None
        }
    except Exception as exc:
        raise RuntimeError(
            f"Could not connect to the local Ollama service: {exc}"
        ) from exc

    if OLLAMA_MODEL not in installed_models:
        available = ", ".join(sorted(installed_models)) or "none"
        raise RuntimeError(
            f"Ollama model '{OLLAMA_MODEL}' is not installed. "
            f"Available models: {available}. Run 'ollama pull {OLLAMA_MODEL}'."
        )

    return ollama


def initialize_voice_engine(engine_module: Any) -> Any:
    try:
        engine = engine_module.init()
        engine.setProperty("rate", 150)
        engine.setProperty("volume", 1.0)
        return engine
    except Exception as exc:
        raise RuntimeError(f"Could not initialize text-to-speech: {exc}") from exc


def speak_result(engine: Any, text: str) -> None:
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as exc:
        report_error(RuntimeError(f"Text-to-speech failed: {exc}"))


def wait_for_wake_word(
    numpy: Any,
    sounddevice: Any,
    wake_model: Any,
) -> None:
    input_stream: Any = sounddevice.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
        blocksize=CHUNK_SIZE,
    )

    try:
        with input_stream as stream:
            print("Listening for 'Hey Jarvis'...")
            while True:
                recording, overflowed = stream.read(CHUNK_SIZE)
                if overflowed:
                    print("Warning: microphone input overflowed.", file=sys.stderr)

                audio = numpy.asarray(recording[:, 0], dtype=numpy.int16)
                peak_level = float(
                    numpy.max(numpy.abs(audio.astype(numpy.int32))) / 32768.0
                )
                if peak_level < MIN_AUDIO_LEVEL:
                    continue

                predictions = cast(
                    dict[str, float],
                    wake_model.predict(audio, timing=False),
                )
                score = max(predictions.values(), default=0.0)
                if score >= WAKE_THRESHOLD:
                    print(f"Wake word detected (score: {score:.2f}).")
                    wake_model.reset()
                    return
    except Exception as exc:
        raise RuntimeError(f"Wake-word microphone stream failed: {exc}") from exc


def ask_ollama(
    ollama: Any,
    prompt: str,
    chat_history: list[dict[str, str]],
) -> str:
    if len(chat_history) >= 21:
        del chat_history[1:3]
    chat_history.append({"role": "user", "content": prompt})

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=chat_history,
        )
    except Exception as exc:
        chat_history.pop()
        raise RuntimeError(f"Ollama chat request failed: {exc}") from exc

    reply = response.message.content.strip()
    if not reply:
        chat_history.pop()
        raise RuntimeError("Ollama returned an empty response.")

    chat_history.append({"role": "assistant", "content": reply})
    return reply


def main() -> int:
    print("Starting Jarvis...")

    try:
        numpy, sounddevice, whisper_model_class, tts_module = load_dependencies(
            include_tts=True
        )
        print("Loading wake-word model...")
        wake_model = load_wake_model()
        print("Loading speech recognition model...")
        whisper_model = create_model(whisper_model_class)
        ollama = load_ollama()
        voice_engine = initialize_voice_engine(tts_module)
    except RuntimeError as exc:
        report_error(exc)
        return 1

    chat_history = [
        {
            "role": "system",
            "content": (
                "You are Jarvis, a helpful voice assistant. "
                "Answer clearly and briefly. You can chat, but you cannot "
                "control the computer except through Jarvis's explicit "
                "allow-listed voice actions."
            ),
        }
    ]
    print("Jarvis is ready. Say 'Hey Jarvis' to talk; say 'stop' to exit.")

    try:
        while True:
            wait_for_wake_word(numpy, sounddevice, wake_model)
            speak_result(voice_engine, "I am listening. What can I do?")

            try:
                audio = record_audio(numpy, sounddevice, COMMAND_SECONDS)
                user_text = transcribe_audio(whisper_model, audio)
            except RuntimeError as exc:
                report_error(exc)
                speak_result(voice_engine, "I could not hear that. Please try again.")
                continue

            if not user_text:
                print("No speech detected.")
                speak_result(voice_engine, "I did not catch that. Please try again.")
                continue

            print(f"You said: {user_text}")
            if user_text.lower().strip(" .,!?:;") in EXIT_COMMANDS:
                speak_result(voice_engine, "Goodbye.")
                return 0

            action_response = execute_voice_action(user_text)
            if action_response is not None:
                print(f"Jarvis: {action_response}")
                speak_result(voice_engine, action_response)
                continue

            try:
                reply = ask_ollama(ollama, user_text, chat_history)
            except RuntimeError as exc:
                report_error(exc)
                speak_result(voice_engine, "I could not get a response from Ollama.")
                continue

            print(f"Jarvis: {reply}")
            speak_result(voice_engine, reply)
    except KeyboardInterrupt:
        print("\nJarvis stopped.")
    except RuntimeError as exc:
        report_error(exc)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
