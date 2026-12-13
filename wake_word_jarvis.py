"""A small offline Jarvis assistant with a spoken wake word and basic commands."""

import re
from datetime import datetime

from jarvis_sound import (
    create_model,
    load_dependencies,
    record_audio,
    report_error,
    speak,
    transcribe_audio,
)
from wake_word import wait_for_wake_word


COMMAND_SECONDS = 5


def respond_to_command(
    command: str,
    now: datetime | None = None,
) -> tuple[str, bool]:
    normalized = re.sub(r"[^\w\s]", "", command.lower()).strip()
    current_time = now or datetime.now()

    if normalized in {"stop", "quit", "exit", "goodbye", "shut down"}:
        return "Goodbye.", True
    if re.search(r"\b(help|what can you do)\b", normalized):
        return "I can tell you the time or date, greet you, or stop listening.", False
    if re.search(r"\b(time|clock)\b", normalized):
        return f"The time is {current_time.strftime('%I:%M %p').lstrip('0')}.", False
    if re.search(r"\b(date|day|today)\b", normalized):
        return f"Today is {current_time.strftime('%A, %B %d, %Y')}.", False
    if re.search(r"\b(hello|hi|hey)\b", normalized):
        return "Hello! How can I help?", False
    if not normalized:
        return "I didn't catch that. Say help to hear what I can do.", False
    return (
        "I can help with the time, date, greetings, or help. "
        "I don't have an online AI service configured.",
        False,
    )


def main() -> int:
    try:
        numpy, sounddevice, model_class, tts_module = load_dependencies(
            include_tts=True
        )
        model = create_model(model_class)
    except RuntimeError as exc:
        report_error(exc)
        return 1

    print("Jarvis is running. Say 'Jarvis' to wake it; press Ctrl+C to stop.")

    try:
        while True:
            wait_for_wake_word(numpy, sounddevice, model)
            print("Jarvis is awake!")
            speak(tts_module, "Yes? What can I do?")

            audio = record_audio(numpy, sounddevice, COMMAND_SECONDS)
            command = transcribe_audio(model, audio)
            if command:
                print(f"Command: {command}")

            response, should_exit = respond_to_command(command)
            print(f"Jarvis: {response}")
            speak(tts_module, response)
            if should_exit:
                return 0
    except KeyboardInterrupt:
        print("\nJarvis stopped.")
    except RuntimeError as exc:
        report_error(exc)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())