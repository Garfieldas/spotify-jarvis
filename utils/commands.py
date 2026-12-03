"""Turn transcribed text into a Command."""

import re
from dataclasses import dataclass
from typing import Optional, Union


@dataclass
class Command:
    action: str
    value: Union[str, int, None] = None
    prefer_artist: bool = False
    artist: Optional[str] = None
    query: Optional[str] = None


SIMPLE_COMMANDS = {
    "pause": ("pause", "stop"),
    "resume": ("resume", "continue", "unpause", "keep playing"),
    "next": ("next", "skip"),
    "previous": ("previous", "go back", "back", "last song", "play previous", "play the previous"),
}

EXACT_COMMANDS = {
    "play": "resume",
    "play music": "resume",
    "play next": "next",
    "play next song": "next",
}

VOLUME_WORDS = ("volume", "louder", "quieter", "turn it", "turn up", "turn down")
VOLUME_UP_WORDS = ("up", "louder", "raise", "increase", "higher")
VOLUME_DOWN_WORDS = ("down", "quieter", "lower", "decrease", "softer")

WORD_NUMBERS = {
    "zero": 0, "ten": 10, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "hundred": 100, "max": 100, "maximum": 100,
}

ARTIST_PREFIXES = ("some music by ", "music by ", "songs by ", "something by ", "artist ", "some ")
SONG_PREFIXES = ("the song ", "song ")
QUEUE_WORD = r"(?:queue|cue|q|que)"
QUEUE_PATTERNS = (
    re.compile(rf"^(?:add|put) (?P<query>.+?) (?:to|in|on|into) (?:the |my )?{QUEUE_WORD}$"),
    re.compile(rf"^{QUEUE_WORD}(?: up)? (?P<query>.+)$"),
    re.compile(r"^play (?P<query>.+) next$"),
)
ARTIST_SEPARATOR = re.compile(r"^(?P<song>.+) (?:by|from) (?P<artist>.+)$")
YES_WORDS = ("yes", "yeah", "yep", "yup", "sure", "do it", "play it", "correct", "right", "ok", "okay")
NO_WORDS = ("no", "nope", "nah", "cancel", "wrong", "stop", "don't", "not")
FILLER_START = re.compile(r"^(hey |ok |okay )?(jarvis |travis |service )?(please |can you |could you )?")
FILLER_END = re.compile(r" (please|on spotify)$")


def clean(text: str) -> str:
    """Lowercase, drop punctuation and filler words like 'hey jarvis' and 'please'."""
    text = text.lower().replace("%", " percent")
    text = re.sub(r"[^a-z0-9' ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = FILLER_START.sub("", text).strip()
    return FILLER_END.sub("", text)


def has_word(text: str, words: tuple) -> bool:
    return any(re.search(rf"\b{word}\b", text) for word in words)


def strip_prefix(text: str, prefixes: tuple) -> tuple[str, bool]:
    """Remove the first matching prefix. Returns the text and whether one was removed."""
    for prefix in prefixes:
        if text.startswith(prefix):
            return text[len(prefix):], True
    return text, False


def find_number(text: str) -> Optional[int]:
    match = re.search(r"\b(\d{1,3})\b", text)
    if match:
        return int(match.group(1))
    for word, number in WORD_NUMBERS.items():
        if re.search(rf"\b{word}\b", text):
            return number
    return None


def parse_volume(text: str) -> Optional[Command]:
    if not ("volume" in text or text.startswith(VOLUME_WORDS)):
        return None
    number = find_number(text)
    if number is not None and "volume" in text:
        return Command("volume_set", max(0, min(100, number)))
    if has_word(text, VOLUME_UP_WORDS):
        return Command("volume_up")
    if has_word(text, VOLUME_DOWN_WORDS):
        return Command("volume_down")
    return None


def parse_simple(text: str) -> Optional[Command]:
    if text in EXACT_COMMANDS:
        return Command(EXACT_COMMANDS[text])
    for action, starts in SIMPLE_COMMANDS.items():
        if text.startswith(starts):
            return Command(action)
    return None


def song_command(action: str, query: str) -> Optional[Command]:
    """Build a Command for a song, artist, or 'song by artist'."""
    query, prefer_artist = strip_prefix(query, ARTIST_PREFIXES)
    query, removed = strip_prefix(query, SONG_PREFIXES)
    if not query:
        return None
    if prefer_artist:
        return Command(action, query, prefer_artist=True, query=query)
    match = ARTIST_SEPARATOR.match(query)
    if match:
        return Command(action, match["song"], artist=match["artist"], query=query)
    return Command(action, query, query=query)


def parse_queue(text: str) -> Optional[Command]:
    for pattern in QUEUE_PATTERNS:
        match = pattern.match(text)
        if match:
            return song_command("queue", match["query"])
    return None


def parse_play(text: str) -> Optional[Command]:
    if not text.startswith("play "):
        return None
    return song_command("play", text[len("play "):])


PARSERS = (parse_volume, parse_simple, parse_queue, parse_play)


def parse(text: str) -> Command:
    cleaned = clean(text)
    for parser in PARSERS:
        command = parser(cleaned)
        if command:
            return command
    return Command("unknown", cleaned)


def parse_answer(text: str) -> bool:
    """True only for a clear yes; anything else counts as no."""
    cleaned = clean(text)
    return has_word(cleaned, YES_WORDS) and not has_word(cleaned, NO_WORDS)
