"""Tests for the allow-listed voice action parser."""

import unittest
from unittest.mock import Mock, patch

from jarvis_actions import execute_voice_action, open_website


class JarvisActionTests(unittest.TestCase):
    @patch("jarvis_actions.open_application", return_value="Opening Calculator.")
    def test_open_app_is_passed_as_a_name(self, open_application: Mock) -> None:
        response = execute_voice_action("Open Calculator")
        self.assertEqual(response, "Opening Calculator.")
        open_application.assert_called_once_with("calculator")

    @patch("jarvis_actions.webbrowser.open", return_value=True)
    def test_website_is_opened_over_https(self, browser_open: Mock) -> None:
        response = open_website("example.com")
        self.assertEqual(response, "Opening example.com.")
        browser_open.assert_called_once_with("https://example.com")

    @patch("jarvis_actions.webbrowser.open")
    def test_website_rejects_non_https_schemes(self, browser_open: Mock) -> None:
        response = open_website("javascript:alert(1)")
        self.assertIn("HTTPS", response)
        browser_open.assert_not_called()

    @patch("jarvis_actions.press_media_key")
    def test_volume_command_uses_the_media_key_allow_list(
        self,
        press_media_key: Mock,
    ) -> None:
        response = execute_voice_action("volume up")
        self.assertEqual(response, "Media command complete: volume up.")
        press_media_key.assert_called_once_with(0xAF)

    @patch("jarvis_actions.webbrowser.open", return_value=True)
    def test_song_command_opens_youtube_music_search(
        self,
        browser_open: Mock,
    ) -> None:
        response = execute_voice_action("Play a popular Telugu song")
        self.assertIn("Select a result to start playback.", response)
        browser_open.assert_called_once_with(
            "https://music.youtube.com/search?q=a+popular+telugu+song"
        )

    def test_arbitrary_terminal_command_is_not_an_action(self) -> None:
        self.assertIsNone(execute_voice_action("run powershell remove files"))

    def test_shutdown_is_not_performed(self) -> None:
        self.assertEqual(
            execute_voice_action("shut down my computer"),
            "I can't shut down or restart your computer by voice.",
        )


if __name__ == "__main__":
    unittest.main()
