"""Shared audio and speech helpers for the Jarvis scripts."""

import sys
from typing import Any


SAMPLE_RATE = 16000


def load_dependencies(
    include_tts: bool = False,
) -> tuple[Any, Any, Any, Any]:
    try:
        import numpy
        import sounddevice  # type: ignore[reportMissingTypeStubs]
        from faster_whisper import WhisperModel  # type: ignore[reportMissingTypeStubs]

        pyttsx3 = None
        if include_tts:
            import pyttsx3 as text_to_speech  # type: ignore[reportMissingTypeStubs]

            pyttsx3 = text_to_speech
    except ImportError as exc:
        raise RuntimeError(
            "A required speech dependency could not be loaded. Install with "
            "'python -m pip install numpy sounddevice faster-whisper pyttsx3'. "
            f"Details: {exc}"
        ) from exc

    return numpy, sounddevice, WhisperModel, pyttsx3


def create_model(model_class: Any) -> Any:
    try:
        return model_class("tiny", device="cpu", compute_type="int8")
    except Exception as exc:
        raise RuntimeError(f"Could not initialize the speech model: {exc}") from exc


def record_audio(
    numpy: Any,
    sounddevice: Any,
    duration: float,
    sample_rate: int = SAMPLE_RATE,
) -> Any:
    try:
        recording = sounddevice.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="int16",
        )
        sounddevice.wait()
    except Exception as exc:
        raise RuntimeError(f"Audio recording failed: {exc}") from exc

    return recording.flatten().astype(numpy.float32) / numpy.float32(32768.0)


def transcribe_audio(model: Any, audio: Any) -> str:
    try:
        segments, _ = model.transcribe(
            audio,
            beam_size=1,
            language="en",
            vad_filter=True,
        )
        return "".join(segment.text for segment in segments).strip()
    except Exception as exc:
        raise RuntimeError(f"Speech transcription failed: {exc}") from exc


def speak(engine_module: Any, text: str) -> None:
    try:
        engine = engine_module.init()
        engine.setProperty("rate", 150)
        engine.say(text)
        engine.runAndWait()
    except Exception as exc:
        raise RuntimeError(f"Text-to-speech failed: {exc}") from exc


def report_error(error: Exception | str) -> None:
    print(f"Error: {error}", file=sys.stderr)