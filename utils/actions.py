"""What Jarvis does for each command. Every action takes (cmd, old_volume)."""

from typing import Optional

from . import spotify_control as spotify
from .audio import play_sound
from .commands import Command
from .config import SoundParams, SpotifyParams
from .spotify_search import find


def play(cmd: Command, old_volume: Optional[int]):
    found = find(cmd)
    if found is None:
        print(f"Couldn't find anything for {cmd.query!r}")
        play_sound(SoundParams.get().error)
        return
    kind, item = found
    if kind == "artist":
        spotify.play_artist(item)
        print(f"Playing: {item['name']} (artist)")
    else:
        spotify.play_track(item)
        print(f"Playing: {item['name']} - {item['artists'][0]['name']}")


def pause(cmd: Command, old_volume: Optional[int]):
    spotify.pause()
    print("Paused")


def resume(cmd: Command, old_volume: Optional[int]):
    spotify.resume()
    print("Resumed")


def next_track(cmd: Command, old_volume: Optional[int]):
    spotify.next_track()
    print("Next track")


def previous_track(cmd: Command, old_volume: Optional[int]):
    spotify.previous_track()
    print("Previous track")


def current_volume(old_volume: Optional[int]) -> int:
    """The volume from before Jarvis turned the music down."""
    if old_volume is not None:
        return old_volume
    return spotify.get_volume() or 50


def volume_up(cmd: Command, old_volume: Optional[int]):
    new = spotify.set_volume(current_volume(old_volume) + SpotifyParams.get().volume_step)
    print(f"Volume: {new}%")


def volume_down(cmd: Command, old_volume: Optional[int]):
    new = spotify.set_volume(current_volume(old_volume) - SpotifyParams.get().volume_step)
    print(f"Volume: {new}%")


def volume_set(cmd: Command, old_volume: Optional[int]):
    new = spotify.set_volume(cmd.value)
    print(f"Volume: {new}%")


def unknown(cmd: Command, old_volume: Optional[int]):
    print("Sorry, I don't know that command.")
    play_sound(SoundParams.get().error)


ACTIONS = {
    "play": play,
    "pause": pause,
    "resume": resume,
    "next": next_track,
    "previous": previous_track,
    "volume_up": volume_up,
    "volume_down": volume_down,
    "volume_set": volume_set,
}


def run_action(cmd: Command, old_volume: Optional[int]):
    ACTIONS.get(cmd.action, unknown)(cmd, old_volume)
