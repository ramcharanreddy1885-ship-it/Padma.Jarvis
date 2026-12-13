"""Test the openWakeWord "Hey Jarvis" detector with the default microphone."""

import sys
from typing import Any, cast

import numpy as np
import sounddevice as sd  # type: ignore[reportMissingTypeStubs]
from openwakeword.model import Model  # type: ignore[reportMissingTypeStubs]
from openwakeword.utils import download_models  # type: ignore[reportMissingTypeStubs]


SAMPLE_RATE = 16000
BLOCK_SIZE = 1280
WAKE_THRESHOLD = 0.3
MIN_AUDIO_LEVEL = 0.05


def load_model() -> Model:
    try:
        download_models(model_names=["hey_jarvis"])
        return Model(
            wakeword_models=["hey_jarvis"],
            inference_framework="onnx",
        )
    except Exception as exc:
        raise RuntimeError(f"Could not load the Hey Jarvis model: {exc}") from exc


def main() -> int:
    print("WAKE WORD TEST: Say 'Hey Jarvis'. Press Ctrl+C to stop.")

    try:
        model: Any = load_model()
        detected = False

        input_stream: Any = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=BLOCK_SIZE,
        )
        with input_stream as stream:
            print("Listening...")
            while True:
                audio, overflowed = stream.read(BLOCK_SIZE)
                if overflowed:
                    print("Warning: microphone input overflowed.", file=sys.stderr)

                audio = audio[:, 0]
                peak_level = float(
                    np.max(np.abs(audio.astype(np.int32))) / 32768.0
                )
                if peak_level < MIN_AUDIO_LEVEL:
                    continue

                predictions = cast(
                    dict[str, float],
                    model.predict(audio, timing=False),
                )
                for raw_name, raw_score in predictions.items():
                    name = str(raw_name)
                    score = float(raw_score)
                    if score > 0.01:
                        print(f"{name}: {score:.4f}")

                    if score >= WAKE_THRESHOLD and not detected:
                        print(f"DETECTED: {name} (score: {score:.4f})")
                        detected = True
                    elif score < WAKE_THRESHOLD:
                        detected = False

    except KeyboardInterrupt:
        print("\nStopped listening.")
        return 0
    except Exception as exc:
        print(f"Error: wake-word test failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
