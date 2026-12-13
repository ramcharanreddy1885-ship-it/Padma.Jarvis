"""Allow-listed desktop actions for voice commands."""

import ctypes
import os
import re
import sys
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus, urlsplit


_BUILTIN_APPS = {
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "notepad": "notepad.exe",
    "settings": "ms-settings:",
}
_MEDIA_KEYS = {
    "mute": 0xAD,
    "unmute": 0xAF,
    "stop": 0xB2,
    "volume up": 0xAF,
    "turn volume up": 0xAF,
    "volume down": 0xAE,
    "turn volume down": 0xAE,
    "play": 0xB3,
    "pause": 0xB3,
    "play pause": 0xB3,
    "toggle playback": 0xB3,
    "next track": 0xB0,
    "previous track": 0xB1,
    "stop music": 0xB2,
}
_WEBSITE_COMMAND = re.compile(
    r"^(?:open|go to|visit|browse to)(?: the)? "
    r"(?:website|web site|site)\s+(.+)$"
)
_DIRECT_WEBSITE_COMMAND = re.compile(r"^(?:go to|visit|browse to)\s+(.+)$")
_DOMAIN = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$"
)


def _normalize_phrase(value: str) -> str:
    return " ".join(value.lower().split())


def _normalize_app_name(value: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value.lower()).split())


def _start_menu_shortcuts(app_name: str) -> list[Path]:
    roots: list[Path] = [
        Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
        / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("PROGRAMDATA", "C:/ProgramData"))
        / "Microsoft/Windows/Start Menu/Programs",
    ]
    target_name = _normalize_app_name(app_name)
    matches: list[Path] = []
    for root in roots:
        if root.is_dir():
            for shortcut in root.rglob("*.lnk"):
                if _normalize_app_name(shortcut.stem) == target_name:
                    matches.append(shortcut)
    return matches


def open_application(app_name: str) -> str:
    if sys.platform != "win32":
        return "Opening desktop apps is only available on Windows."

    normalized_name = _normalize_app_name(app_name)
    executable = _BUILTIN_APPS.get(normalized_name)
    if executable is not None:
        os.startfile(executable)
        return f"Opening {app_name}."

    shortcuts = _start_menu_shortcuts(app_name)
    if len(shortcuts) == 1:
        os.startfile(str(shortcuts[0]))
        return f"Opening {app_name}."
    if len(shortcuts) > 1:
        return (
            f"I found more than one app named {app_name}. "
            "Please say its full Start Menu name."
        )
    return (
        f"I couldn't find an app named {app_name} in the Start Menu. "
        "Try its exact app name."
    )


def open_website(address: str) -> str:
    address = address.strip().rstrip(".,!?")
    candidate = address if "://" in address else f"https://{address}"
    parsed = urlsplit(candidate)
    hostname = parsed.hostname or ""

    try:
        has_port = parsed.port is not None
    except ValueError:
        has_port = True

    if (
        parsed.scheme != "https"
        or parsed.username is not None
        or parsed.password is not None
        or has_port
        or not _DOMAIN.fullmatch(hostname)
    ):
        return "I can only open secure HTTPS websites with a valid domain name."

    if not webbrowser.open(candidate):
        return "I couldn't open the website in your default browser."
    return f"Opening {hostname}."


def search_youtube_music(query: str) -> str:
    query = query.strip()
    if not query:
        return "Tell me the name of the song you want to hear."

    url = f"https://music.youtube.com/search?q={quote_plus(query)}"
    if not webbrowser.open(url):
        return "I couldn't open YouTube Music in your default browser."
    return (
        f"Opening YouTube Music results for {query}. "
        "Select a result to start playback."
    )


def press_media_key(virtual_key: int) -> None:
    if sys.platform != "win32":
        raise OSError("Media controls are only available on Windows.")

    user32 = ctypes.windll.user32
    user32.keybd_event(virtual_key, 0, 0, 0)
    user32.keybd_event(virtual_key, 0, 0x0002, 0)


def execute_voice_action(command: str) -> str | None:
    phrase = _normalize_phrase(command.strip(" .,!?:;"))
    if phrase in {"help", "what can you do"}:
        return (
            "I can answer questions, open an installed app by its exact Start "
            "Menu name, open a secure website, search YouTube Music for a song, "
            "and control volume or media. I don't run terminal commands or "
            "change files or system settings."
        )

    if re.fullmatch(
        r"(?:shut ?down|restart|reboot)\s+(?:(?:my|the)\s+)?"
        r"(?:computer|pc|laptop|system|windows)",
        phrase,
    ):
        return "I can't shut down or restart your computer by voice."

    website_match = _WEBSITE_COMMAND.fullmatch(phrase)
    if website_match is None:
        website_match = _DIRECT_WEBSITE_COMMAND.fullmatch(phrase)
    if website_match is not None:
        return open_website(website_match.group(1))

    media_key = _MEDIA_KEYS.get(phrase)
    if media_key is not None:
        try:
            press_media_key(media_key)
        except OSError as exc:
            return f"I couldn't control media: {exc}"
        return f"Media command complete: {phrase}."

    song_match = re.fullmatch(r"play\s+(?:the song\s+)?(.+)", phrase)
    if song_match is not None:
        return search_youtube_music(song_match.group(1))

    app_match = re.fullmatch(r"(?:open|launch|start)\s+(.+)", phrase)
    if app_match is not None:
        app_name = app_match.group(1).strip()
        if app_name in {"website", "web site", "site"}:
            return "Say “open website” followed by a domain name."
        try:
            return open_application(app_name)
        except OSError as exc:
            return f"I couldn't open {app_name}: {exc}"

    return None
