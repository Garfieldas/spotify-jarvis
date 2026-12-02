"""Controlling playback on the Mac's Spotify app."""

import subprocess
import time
from typing import Optional

import spotipy

from .config import SpotifyConnection, SpotifyParams


def spotify_client() -> spotipy.Spotify:
    return SpotifyConnection.get().client


def find_computer(devices: list) -> Optional[dict]:
    computers = [device for device in devices if device["type"] == "Computer"]
    if not computers:
        return None
    return next((device for device in computers if device["is_active"]), computers[0])


def get_device_id() -> str:
    """The Mac's Spotify device id. Opens Spotify if it isn't running."""
    deadline = time.time() + SpotifyParams.get().open_timeout
    opened = False
    while True:
        computer = find_computer(spotify_client().devices()["devices"])
        if computer:
            return computer["id"]
        if not opened:
            print("Spotify isn't open - opening it...")
            subprocess.run(["open", "-a", "Spotify"])
            opened = True
        if time.time() > deadline:
            raise RuntimeError("Spotify didn't show up. Is it logged in?")
        time.sleep(1)


def get_active_device_id() -> str:
    """Like get_device_id, but also moves playback to the Mac if it was playing somewhere else."""
    device_id = get_device_id()
    playback = spotify_client().current_playback()
    if not playback or playback["device"]["id"] != device_id:
        spotify_client().transfer_playback(device_id, force_play=False)
        time.sleep(0.5)
    return device_id


def play_track(track: dict):
    """Play the track inside its album, so next and previous work."""
    spotify_client().start_playback(device_id=get_device_id(),
                                    context_uri=track["album"]["uri"],
                                    offset={"uri": track["uri"]})


def add_to_queue(track: dict):
    spotify_client().add_to_queue(track["uri"], device_id=get_active_device_id())


def play_artist(artist: dict):
    spotify_client().start_playback(device_id=get_device_id(), context_uri=artist["uri"])


def ignore_already_in_state(action):
    """Spotify answers 403 when pausing while paused or resuming while playing; that's fine."""
    try:
        action()
    except spotipy.SpotifyException as error:
        if error.http_status != 403:
            raise


def pause():
    ignore_already_in_state(lambda: spotify_client().pause_playback(device_id=get_active_device_id()))


def resume():
    ignore_already_in_state(lambda: spotify_client().start_playback(device_id=get_active_device_id()))


def next_track():
    spotify_client().next_track(device_id=get_active_device_id())


def previous_track():
    spotify_client().previous_track(device_id=get_active_device_id())


def get_volume() -> Optional[int]:
    playback = spotify_client().current_playback()
    return playback["device"]["volume_percent"] if playback else None


def set_volume(percent: int) -> int:
    percent = max(0, min(100, int(percent)))
    spotify_client().volume(percent, device_id=get_active_device_id())
    return percent


def change_volume(step: int) -> int:
    """Raise or lower the volume by step. Starts from the middle if Spotify reports no volume."""
    current = get_volume()
    if current is None:
        current = 50
    return set_volume(current + step)


def duck() -> Optional[int]:
    """Turn the music down while Jarvis listens. Returns the old volume, or None if nothing was playing."""
    try:
        playback = spotify_client().current_playback()
        if not playback or not playback["is_playing"]:
            return None
        old_volume = playback["device"]["volume_percent"]
        duck_volume = SpotifyParams.get().duck_volume
        if old_volume > duck_volume:
            spotify_client().volume(duck_volume)
        return old_volume
    except Exception as error:
        print("Couldn't lower Spotify volume:", error)
        return None


def restore(old_volume: Optional[int]):
    """Put the volume back to what duck() saved."""
    if old_volume is None:
        return
    try:
        spotify_client().volume(old_volume)
    except Exception as error:
        print("Couldn't restore Spotify volume:", error)
