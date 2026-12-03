"""What Jarvis does for each command. Every action takes the parsed Command."""

from typing import Callable

from . import spotify_control as spotify
from .audio import play_sound, speak
from .commands import Command
from .config import SoundParams, SpotifyParams, VoiceParams
from .spotify_search import find, search_tracks

Ask = Callable[[str], bool]


def describe_found(kind: str, item: dict) -> str:
    params = VoiceParams.get()
    if kind == "artist":
        return params.artist_question.format(name=item["name"])
    return params.track_question.format(name=item["name"], artist=item["artists"][0]["name"])


def not_found(cmd: Command):
    print(f"Couldn't find anything for {cmd.query!r}")
    play_sound(SoundParams.get().error)
    speak(VoiceParams.get().not_found)


def approved(kind: str, item: dict, ask: Ask) -> bool:
    """Ask whether this is the right one, unless asking is turned off."""
    params = VoiceParams.get()
    if not params.confirm or ask(describe_found(kind, item)):
        return True
    print("Cancelled")
    speak(params.cancelled)
    return False


def play(cmd: Command, ask: Ask):
    found = find(cmd)
    if found is None:
        not_found(cmd)
        return
    kind, item = found
    if not approved(kind, item, ask):
        return
    if kind == "artist":
        spotify.play_artist(item)
    else:
        spotify.play_track(item)
    print(f"Playing: {describe_found(kind, item)}")
    speak(VoiceParams.get().playing)


def queue(cmd: Command, ask: Ask):
    found = find(cmd)
    if found is not None and found[0] == "artist":
        tracks = search_tracks(f"artist:{found[1]['name']}")
        found = ("track", tracks[0]) if tracks else None
    if found is None:
        not_found(cmd)
        return
    kind, track = found
    if not approved(kind, track, ask):
        return
    spotify.add_to_queue(track)
    print(f"Queued: {describe_found(kind, track)}")
    speak(VoiceParams.get().queued)


def pause(cmd: Command, ask: Ask):
    spotify.pause()
    print("Paused")


def resume(cmd: Command, ask: Ask):
    spotify.resume()
    print("Resumed")


def next_track(cmd: Command, ask: Ask):
    spotify.next_track()
    print("Next track")


def previous_track(cmd: Command, ask: Ask):
    spotify.previous_track()
    print("Previous track")


def volume_up(cmd: Command, ask: Ask):
    new = spotify.change_volume(SpotifyParams.get().volume_step)
    print(f"Volume: {new}%")


def volume_down(cmd: Command, ask: Ask):
    new = spotify.change_volume(-SpotifyParams.get().volume_step)
    print(f"Volume: {new}%")


def volume_set(cmd: Command, ask: Ask):
    new = spotify.set_volume(cmd.value)
    print(f"Volume: {new}%")


def unknown(cmd: Command, ask: Ask):
    print("Sorry, I don't know that command.")
    play_sound(SoundParams.get().error)


ACTIONS = {
    "play": play,
    "queue": queue,
    "pause": pause,
    "resume": resume,
    "next": next_track,
    "previous": previous_track,
    "volume_up": volume_up,
    "volume_down": volume_down,
    "volume_set": volume_set,
}


def run_action(cmd: Command, ask: Ask):
    action = ACTIONS.get(cmd.action)
    if action is None:
        unknown(cmd, ask)
        return
    play_sound(SoundParams.get().action)
    action(cmd, ask)
