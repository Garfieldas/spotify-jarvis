"""All of Jarvis's settings. Call `SomeClass.get()` to always get the same single object."""

import os
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyOAuth

PROJECT_DIR = Path(__file__).resolve().parent.parent


class Singleton:
    """Base class: `get()` creates the object once and then always returns that same one."""

    @classmethod
    @cache
    def get(cls):
        return cls.create()

    @classmethod
    def create(cls):
        return cls()


@dataclass(frozen=True)
class SpotifySecrets(Singleton):
    """Spotify app keys, read from the .env file."""
    client_id: str
    client_secret: str
    redirect_uri: str
    scope: str = "user-library-read user-read-playback-state user-modify-playback-state"

    @classmethod
    def create(cls):
        load_dotenv(PROJECT_DIR / ".env")
        values = {
            "client_id": os.getenv("SPOTIFY_CLIENT_ID"),
            "client_secret": os.getenv("SPOTIFY_CLIENT_SECRET"),
            "redirect_uri": os.getenv("SPOTIFY_REDIRECT_URI"),
        }
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise RuntimeError(f"Missing in .env: {', '.join(missing)}")
        return cls(**values)


@dataclass(frozen=True)
class SpotifyConnection(Singleton):
    """The one logged-in spotipy client the whole app shares."""
    client: spotipy.Spotify

    @classmethod
    def create(cls):
        secrets = SpotifySecrets.get()
        return cls(client=spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=secrets.client_id,
            client_secret=secrets.client_secret,
            redirect_uri=secrets.redirect_uri,
            scope=secrets.scope,
            cache_path=str(PROJECT_DIR / ".cache"),
        )))


@dataclass(frozen=True)
class SpotifyParams(Singleton):
    """Volume and device settings."""
    duck_volume: int = 20
    volume_step: int = 10
    open_timeout: int = 15


@dataclass(frozen=True)
class SearchParams(Singleton):
    """How strictly a found song must match what you said."""
    min_similarity: float = 0.6
    results_per_search: int = 10
    version_penalty: float = 0.5
    version_words: tuple = ("live", "remix", "acoustic", "version", "edit", "remaster",
                            "instrumental", "karaoke", "cover", "sped up", "slowed")


@dataclass(frozen=True)
class AudioParams(Singleton):
    """Microphone settings."""
    sample_rate: int = 16000
    chunk: int = 1280
    gain: float = 3.0

    @property
    def chunk_seconds(self) -> float:
        return self.chunk / self.sample_rate


@dataclass(frozen=True)
class WakeWordParams(Singleton):
    """How sensitive 'Hey Jarvis' detection is."""
    model_name: str = "hey_jarvis"
    threshold: float = 0.15
    confirm_hits: int = 2
    confirm_window: int = 6


@dataclass(frozen=True)
class RecordingParams(Singleton):
    """When to stop recording a command."""
    speech_probability: float = 0.5
    end_silence: float = 0.8
    no_speech_timeout: float = 4.0
    max_seconds: float = 8.0
    vad_frame_size: int = 640


@dataclass(frozen=True)
class WhisperParams(Singleton):
    """Speech-to-text model settings."""
    model_name: str = "small.en"
    device: str = "cpu"
    compute_type: str = "int8"
    beam_size: int = 5
    command_hint: str = (
        "Voice commands for Spotify: play, pause, resume, next, previous, "
        "add to queue, volume up, volume down, volume 50."
    )
    answer_hint: str = "Yes or no."


@dataclass(frozen=True)
class SoundParams(Singleton):
    """Feedback sounds."""
    DEFAULT_PATH: str = str(PROJECT_DIR / "sounds")
    startup: str = "startup.mp3"
    heard: str = "voice_listen.mp3"
    action: str = "action.mp3"
    error: str = "error.mp3"


@dataclass(frozen=True)
class VoiceParams(Singleton):
    """How Jarvis talks back."""
    voice: str = "Daniel"
    rate: int = 185
    confirm: bool = True
    track_question: str = "{name} by {artist}?"
    artist_question: str = "{name}, the artist?"
    playing: str = "Playing."
    queued: str = "Added to the queue."
    cancelled: str = "Never mind."
    not_found: str = "Sorry, I couldn't find that."
