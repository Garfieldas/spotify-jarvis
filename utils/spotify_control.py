"""Everything that talks to Spotify (via the Web API, using spotipy)."""

import re
import subprocess
import time
from difflib import SequenceMatcher
from typing import Optional

import spotipy

from .config import SpotifyConnection, SpotifyParams


def _sp() -> spotipy.Spotify:
    return SpotifyConnection.get().client


# ---------- finding the Mac's Spotify ----------

def get_device_id() -> str:
    """Return the Mac's Spotify device id. Opens Spotify if it isn't running."""
    sp = _sp()
    opened = False
    deadline = time.time() + SpotifyParams.get().open_timeout
    while True:
        computers = [d for d in sp.devices()["devices"] if d["type"] == "Computer"]
        if computers:
            active = next((d for d in computers if d["is_active"]), computers[0])
            return active["id"]

        if not opened:
            print("Spotify isn't open - opening it...")
            subprocess.run(["open", "-a", "Spotify"])
            opened = True
        if time.time() > deadline:
            raise RuntimeError("Spotify didn't show up. Is it logged in?")
        time.sleep(1)


def get_active_device_id() -> str:
    """Like get_device_id, but also makes the Mac the active device
    (needed for pause/next/volume if music was playing somewhere else)."""
    sp = _sp()
    device_id = get_device_id()
    playback = sp.current_playback()
    if not playback or playback["device"]["id"] != device_id:
        sp.transfer_playback(device_id, force_play=False)
        time.sleep(0.5)
    return device_id


# ---------- searching ----------

def _simplify(name: str) -> str:
    """'The Beatles!' -> 'beatles' (for comparing names loosely)."""
    name = re.sub(r"[^a-z0-9 ]", "", name.lower()).strip()
    return re.sub(r"^the ", "", name)


MIN_SIMILARITY = 0.6
# words that mark "not the original version"
VERSION_WORDS = ("live", "remix", "acoustic", "version", "edit", "remaster",
                 "instrumental", "karaoke", "cover", "sped up", "slowed")


def _similar(a: str, b: str) -> float:
    """0..1 - how alike two names are ('adel' vs 'Adele' ~ 0.9)."""
    return SequenceMatcher(None, _simplify(a), _simplify(b)).ratio()


def _search_tracks(q: str, limit: int = 10) -> list:
    return _sp().search(q=q, type="track", limit=limit)["tracks"]["items"]


def _best_track(tracks: list, song: str, artist: Optional[str] = None):
    """Pick the track that best matches the song title (and artist, if given).
    Prefers the original over live/remix/etc. unless you asked for one."""
    best, best_score = None, 0.0
    for track in tracks:
        # compare against the title without " - Live ..." / " (Remastered)" parts
        title = re.split(r" - | \(", track["name"])[0]
        title_score = _similar(title, song)
        if title_score < MIN_SIMILARITY:
            continue

        score = title_score
        if artist:
            artist_score = max(_similar(a["name"], artist) for a in track["artists"])
            if artist_score < MIN_SIMILARITY:
                continue
            score += artist_score

        name = track["name"].lower()
        if any(re.search(rf"\b{w}\b", name) and w not in song for w in VERSION_WORDS):
            score -= 0.5
        if score > best_score:
            best, best_score = track, score
    return best


def find(cmd):
    """Work out what to play for a 'play' Command.
    Returns ("artist", item), ("track", item) or None."""
    sp = _sp()
    song, artist, query = cmd.value, cmd.artist, cmd.query or cmd.value

    # 1. "yellow by coldplay" -> that song by that artist
    if artist:
        candidates = (_search_tracks(f"track:{song} artist:{artist}")
                      + _search_tracks(f"{song} {artist}"))
        track = _best_track(candidates, song, artist)
        if track:
            return "track", track
        # 2. no match: the "by" was probably part of the title ("stand by me")
        track = _best_track(_search_tracks(query), query)
        if track:
            return "track", track

    artists = sp.search(q=query, type="artist", limit=1)["artists"]["items"]
    # "play queen" -> if the query IS an artist's name, play that artist
    if artists and (cmd.prefer_artist or _simplify(artists[0]["name"]) == _simplify(query)):
        return "artist", artists[0]

    # 3. just a song name: best title match, original version preferred
    tracks = _search_tracks(query)
    track = _best_track(tracks, query)
    if track:
        return "track", track
    if tracks:
        return "track", tracks[0]
    if artists:
        return "artist", artists[0]
    return None


# ---------- controls ----------

def play(cmd) -> Optional[str]:
    """Search and play a 'play' Command. Returns what's playing, or None."""
    found = find(cmd)
    if found is None:
        return None
    kind, item = found
    device_id = get_device_id()

    if kind == "artist":
        _sp().start_playback(device_id=device_id, context_uri=item["uri"])
        return f"{item['name']} (artist)"

    # a song: play its album, starting at this song, so next/previous work
    _sp().start_playback(device_id=device_id,
                         context_uri=item["album"]["uri"],
                         offset={"uri": item["uri"]})
    return f"{item['name']} - {item['artists'][0]['name']}"


def pause():
    try:
        _sp().pause_playback(device_id=get_active_device_id())
    except spotipy.SpotifyException as e:
        if e.http_status != 403:  # 403 = already paused, that's fine
            raise


def resume():
    try:
        _sp().start_playback(device_id=get_active_device_id())
    except spotipy.SpotifyException as e:
        if e.http_status != 403:  # 403 = already playing, that's fine
            raise


def next_track():
    _sp().next_track(device_id=get_active_device_id())


def previous_track():
    _sp().previous_track(device_id=get_active_device_id())


def get_volume() -> Optional[int]:
    playback = _sp().current_playback()
    return playback["device"]["volume_percent"] if playback else None


def set_volume(percent: int):
    percent = max(0, min(100, int(percent)))  # keep it within 0-100
    _sp().volume(percent, device_id=get_active_device_id())


# ---------- turning the music down while Jarvis listens ----------

def duck() -> Optional[int]:
    """Lower the volume. Returns the old volume, or None if nothing was playing."""
    try:
        playback = _sp().current_playback()
        if not playback or not playback["is_playing"]:
            return None
        old_volume = playback["device"]["volume_percent"]
        duck_volume = SpotifyParams.get().duck_volume
        if old_volume > duck_volume:
            _sp().volume(duck_volume)
        return old_volume
    except Exception as e:
        print("Couldn't lower Spotify volume:", e)
        return None


def restore(old_volume: Optional[int]):
    """Put the volume back to what duck() saved."""
    if old_volume is None:
        return
    try:
        _sp().volume(old_volume)
    except Exception as e:
        print("Couldn't restore Spotify volume:", e)
