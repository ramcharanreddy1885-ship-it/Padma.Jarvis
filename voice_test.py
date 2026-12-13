import sys
from typing import Any


def require_dependency(module_name: str) -> Any | None:
    try:
        return __import__(module_name)
    except ImportError as exc:
        print(
            f"Error: the '{module_name}' package could not be loaded.",
            file=sys.stderr,
        )
        print(f"Details: {exc}", file=sys.stderr)
        return None


def main() -> int:
    np = require_dependency("numpy")
    sd = require_dependency("sounddevice")
    pyttsx3 = require_dependency("pyttsx3")
    faster_whisper = require_dependency("faster_whisper")

    if np is None or sd is None or pyttsx3 is None or faster_whisper is None:
        print(
            "Install the dependencies with:\n"
            "python -m pip install numpy sounddevice pyttsx3 faster-whisper",
            file=sys.stderr,
        )
        return 1

    print("Listening... Speak now (3 seconds)")

    samplerate = 16000
    duration = 3
    print(f"Recording for {duration} seconds...")

    try:
        recording = sd.rec(
            int(duration * samplerate),
            samplerate=samplerate,
            channels=1,
            dtype="int16",
        )
        sd.wait()
    except Exception as exc:
        print(f"Error: audio recording failed: {exc}", file=sys.stderr)
        return 1

    print("Recording complete!")

    audio_float = recording.flatten().astype(np.float32) / np.float32(32768.0)

    print("Processing audio...")

    try:
        model = faster_whisper.WhisperModel(
            "tiny",
            device="cpu",
            compute_type="int8",
        )
        segments, _ = model.transcribe(
            audio_float,
            beam_size=1,
            language="en",
        )
        text = "".join(segment.text for segment in segments).strip()
    except Exception as exc:
        print(f"Error: speech transcription failed: {exc}", file=sys.stderr)
        return 1

    print(f"You said: {text}" if text else "No speech detected.")

    if text:
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 150)
            engine.say(text)
            engine.runAndWait()
        except Exception as exc:
            print(f"Warning: text-to-speech failed: {exc}", file=sys.stderr)

    print("Task complete!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())