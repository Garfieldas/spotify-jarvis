"""Turn transcribed text (e.g. "Play Queen.") into a command Jarvis can run."""

import re
from dataclasses import dataclass
from typing import Optional, Union


@dataclass
class Command:
    # one of: play, pause, resume, next, previous,
    #         volume_up, volume_down, volume_set, unknown
    action: str
    value: Union[str, int, None] = None   # song/artist for play, % for volume_set
    prefer_artist: bool = False           # "play some queen" / "play music by queen"
    artist: Optional[str] = None          # "play yellow by coldplay" -> "coldplay"
    query: Optional[str] = None           # full text after "play", e.g. "yellow by coldplay"


# "<song> by <artist>" / "<song> from <artist>"
ARTIST_SEPARATOR = re.compile(r"^(?P<song>.+) (?:by|from) (?P<artist>.+)$")


WORD_NUMBERS = {
    "zero": 0, "ten": 10, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "hundred": 100, "max": 100, "maximum": 100,
}

# words people (or Whisper) put in front of the real command
FILLER_START = r"^(hey |ok |okay )?(jarvis |travis |service )?(please |can you |could you )?"


def clean(text: str) -> str:
    """'Hey Jarvis, Play Queen!' -> 'play queen'"""
    text = text.lower().replace("%", " percent")
    text = re.sub(r"[^a-z0-9' ]", " ", text)       # drop punctuation
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(FILLER_START, "", text).strip()
    text = re.sub(r" (please|on spotify)$", "", text)
    return text


def _find_number(text: str) -> Optional[int]:
    match = re.search(r"\b(\d{1,3})\b", text)
    if match:
        return int(match.group(1))
    for word, number in WORD_NUMBERS.items():
        if re.search(rf"\b{word}\b", text):
            return number
    return None


def parse(text: str) -> Command:
    t = clean(text)
    if not t:
        return Command("unknown")

    # --- volume ---
    if "volume" in t or t.startswith(("louder", "quieter", "turn it", "turn up", "turn down")):
        number = _find_number(t)
        if number is not None and "volume" in t:
            return Command("volume_set", max(0, min(100, number)))
        if re.search(r"\b(up|louder|raise|increase|higher)\b", t):
            return Command("volume_up")
        if re.search(r"\b(down|quieter|lower|decrease|softer)\b", t):
            return Command("volume_down")

    # --- simple controls ---
    if t.startswith(("pause", "stop")):
        return Command("pause")
    if t.startswith(("resume", "continue", "unpause", "keep playing")) or t in ("play", "play music"):
        return Command("resume")
    if t.startswith(("next", "skip")):
        return Command("next")
    if t.startswith(("previous", "go back", "back", "last song", "play previous", "play the previous")):
        return Command("previous")

    # --- play something ---
    if t.startswith("play "):
        query = t[len("play "):]
        prefer_artist = False
        for prefix in ("some music by ", "music by ", "songs by ", "something by ", "artist ", "some "):
            if query.startswith(prefix):
                query = query[len(prefix):]
                prefer_artist = True
                break
        for prefix in ("the song ", "song "):
            if query.startswith(prefix):
                query = query[len(prefix):]
                break
        if not query:
            return Command("unknown", t)
        if prefer_artist:
            return Command("play", query, prefer_artist=True, query=query)

        # split on the LAST "by"/"from": "stand by me by ben e king" -> "stand by me" + "ben e king"
        # (the regex's greedy song part makes it pick the last one)
        match = ARTIST_SEPARATOR.match(query)
        if match:
            return Command("play", match["song"], artist=match["artist"], query=query)
        return Command("play", query, query=query)

    return Command("unknown", t)


if __name__ == "__main__":
    # quick self-test: python -m utils.commands
    examples = [
        "Play Bohemian Rhapsody.", "Hey Jarvis, play Queen!", "Play some Daft Punk",
        "Play Yellow by Coldplay", "Play Yellow from Coldplay", "Play Stand By Me",
        "Play Stand by me by Ben E King", "Play the song Fix You by Cold Play", "Pause.", "Stop the music", "Resume", "Play",
        "Next song", "Skip.", "Previous.", "Go back", "Volume up", "Turn it down",
        "Volume 50", "Set the volume to 30%", "Volume fifty", "What's the weather?",
    ]
    for example in examples:
        print(f"{example!r:32} -> {parse(example)}")
