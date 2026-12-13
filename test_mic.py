"""Continuously display microphone levels; stop with Ctrl+C."""

import sys
from typing import Any

import numpy as np
import sounddevice as sd  # type: ignore[reportMissingTypeStubs]


def main() -> int:
    print("MIC TEST: Speak now. Press Ctrl+C to stop.")

    try:
        input_stream: Any = sd.InputStream(
            samplerate=16000,
            channels=1,
            dtype="float32",
            blocksize=16000,
        )
        with input_stream as stream:
            while True:
                audio, overflowed = stream.read(16000)
                if overflowed:
                    print("Warning: microphone input overflowed.", file=sys.stderr)

                level = float(np.max(np.abs(audio)))
                print(f"Audio level: {level:.4f} (strong input is typically above 0.3)")
    except KeyboardInterrupt:
        print("\nMicrophone test stopped.")
        return 0
    except Exception as exc:
        print(f"Error: microphone test failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())