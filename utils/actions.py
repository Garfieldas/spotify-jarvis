"""What Jarvis does for each command. Every action takes the parsed Command."""

from . import spotify_control as spotify
from .audio import play_sound
from .commands import Command
from .config import SoundParams, SpotifyParams
from .spotify_search import find, search_tracks


def play(cmd: Command):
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


def queue(cmd: Command):
    found = find(cmd)
    kind, item = found if found else (None, None)
    track = search_tracks(f"artist:{item['name']}")[0] if kind == "artist" else item
    if track is None:
        print(f"Couldn't find anything for {cmd.query!r}")
        play_sound(SoundParams.get().error)
        return
    spotify.add_to_queue(track)
    print(f"Queued: {track['name']} - {track['artists'][0]['name']}")


def pause(cmd: Command):
    spotify.pause()
    print("Paused")


def resume(cmd: Command):
    spotify.resume()
    print("Resumed")


def next_track(cmd: Command):
    spotify.next_track()
    print("Next track")


def previous_track(cmd: Command):
    spotify.previous_track()
    print("Previous track")


def volume_up(cmd: Command):
    new = spotify.change_volume(SpotifyParams.get().volume_step)
    print(f"Volume: {new}%")


def volume_down(cmd: Command):
    new = spotify.change_volume(-SpotifyParams.get().volume_step)
    print(f"Volume: {new}%")


def volume_set(cmd: Command):
    new = spotify.set_volume(cmd.value)
    print(f"Volume: {new}%")


def unknown(cmd: Command):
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


def run_action(cmd: Command):
    action = ACTIONS.get(cmd.action)
    if action is None:
        unknown(cmd)
        return
    play_sound(SoundParams.get().action)
    action(cmd)
