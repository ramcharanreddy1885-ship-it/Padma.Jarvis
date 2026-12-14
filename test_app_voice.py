"""Tests for voice input in the dashboard."""

import unittest
from pathlib import Path
from typing import cast
from unittest.mock import patch

from streamlit.typing import UploadedFile

from app import transcribe_voice


class FakeAudioUpload:
    def getvalue(self) -> bytes:
        return b"sample wav data"


class DashboardVoiceTests(unittest.TestCase):
    def test_transcription_uses_and_cleans_up_temporary_audio(self) -> None:
        with (
            patch("app.load_whisper_model", return_value=object()) as load_model,
            patch("app.transcribe_audio") as transcribe,
        ):
            def read_audio(model: object, path: str) -> str:
                self.assertIs(model, load_model.return_value)
                self.assertEqual(Path(path).read_bytes(), b"sample wav data")
                return "spoken request"

            transcribe.side_effect = read_audio
            result = transcribe_voice(cast(UploadedFile, FakeAudioUpload()))

        self.assertEqual(result, "spoken request")
        transcribe.assert_called_once()
        temporary_path = Path(transcribe.call_args.args[1])
        self.assertFalse(temporary_path.exists())


if __name__ == "__main__":
    unittest.main()
