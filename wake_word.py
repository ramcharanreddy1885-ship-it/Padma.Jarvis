"""Listen continuously for the spoken wake word "Jarvis"."""

import re
from typing import Any

from jarvis_sound import (
    create_model,
    load_dependencies,
    record_audio,
    report_error,
    transcribe_audio,
)


CHUNK_SECONDS = 3


def wait_for_wake_word(numpy: Any, sounddevice: Any, model: Any) -> None:
    while True:
        audio = record_audio(numpy, sounddevice, CHUNK_SECONDS)
        text = transcribe_audio(model, audio)

        if text:
            print(f"Heard: {text}")

        if re.search(r"\bjarvis\b", text, re.IGNORECASE):
            return


def main() -> int:
    try:
        numpy, sounddevice, model_class, _ = load_dependencies()
        model = create_model(model_class)
    except RuntimeError as exc:
        report_error(exc)
        return 1

    print("Listening for 'Jarvis'. Press Ctrl+C to stop.")
    try:
        while True:
            wait_for_wake_word(numpy, sounddevice, model)
            print("Jarvis is awake!")
    except KeyboardInterrupt:
        print("\nStopped listening.")
    except RuntimeError as exc:
        report_error(exc)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())