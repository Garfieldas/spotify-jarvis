"""All of Jarvis's settings in one place.

Every class here is a singleton: call `Something.get()` anywhere and you
always get the same, single object (it's created the first time you ask).
"""

import os
from dataclasses import dataclass
from functools import cache

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyOAuth


class Singleton:
    """Base class: `get()` builds the object once, then returns that same one."""

    @classmethod
    @cache  # remembers the result per class -> only ever one instance
    def get(cls):
        return cls._create()

    @classmethod
    def _create(cls):
        return cls()


# ---------- secrets & Spotify connection ----------

@dataclass(frozen=True)
class SpotifySecrets(Singleton):
    """Read from the .env file - never hardcode these."""
    client_id: str
    client_secret: str
    redirect_uri: str
    scope: str = "user-library-read user-read-playback-state user-modify-playback-state"

    @classmethod
    def _create(cls):
        load_dotenv()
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
    def _create(cls):
        secrets = SpotifySecrets.get()
        return cls(client=spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=secrets.client_id,
            client_secret=secrets.client_secret,
            redirect_uri=secrets.redirect_uri,
            scope=secrets.scope,
        )))


@dataclass(frozen=True)
class SpotifyParams(Singleton):
    duck_volume: int = 20     # volume (%) while Jarvis listens to you
    volume_step: int = 10     # how much "volume up/down" changes it
    open_timeout: int = 15    # seconds to wait for Spotify after opening it


# ---------- audio & model params ----------

@dataclass(frozen=True)
class AudioParams(Singleton):
    sample_rate: int = 16000  # both openWakeWord and Whisper want 16 kHz
    chunk: int = 1280         # 80 ms of audio per read
    gain: float = 3.0         # boost quiet mic audio (1.0 = no boost)

    @property
    def chunk_seconds(self) -> float:
        return self.chunk / self.sample_rate


@dataclass(frozen=True)
class WakeWordParams(Singleton):
    model_name: str = "hey_jarvis"
    threshold: float = 0.15   # lower = triggers more easily
    confirm_hits: int = 2     # hits needed close together...
    confirm_window: int = 6   # ...within this many chunks (~0.5 s)


@dataclass(frozen=True)
class RecordingParams(Singleton):
    speech_probability: float = 0.5  # how sure the voice detector must be
    end_silence: float = 0.8         # seconds of quiet = you're done talking
    no_speech_timeout: float = 4.0   # give up if you say nothing this long
    max_seconds: float = 8.0         # never record longer than this
    vad_frame_size: int = 640


@dataclass(frozen=True)
class WhisperParams(Singleton):
    model_name: str = "small.en"     # tiny.en / base.en / small.en / medium.en
    device: str = "cpu"
    compute_type: str = "int8"
    beam_size: int = 5
    command_hint: str = (
        "Voice commands for Spotify: play, pause, resume, next, previous, "
        "volume up, volume down, volume 50."
    )


@dataclass(frozen=True)
class SoundParams(Singleton):
    heard: str = "/System/Library/Sounds/Tink.aiff"   # "I heard Hey Jarvis"
    error: str = "/System/Library/Sounds/Basso.aiff"  # "something went wrong"
