"""Jarvis: say "Hey Jarvis", then a command, to control Spotify.

Run:  python main.py      (Ctrl+C to stop)
"""

from typing import Optional

from utils import spotify_control as spotify
from utils.commands import Command, parse
from utils.config import SoundParams, SpotifyParams
from utils.listener import Listener, play_sound


def run_command(cmd: Command, old_volume: Optional[int]) -> bool:
    """Do what the command says. Returns True if it changed the volume
    (then we must NOT put the old volume back afterwards)."""
    if cmd.action == "play":
        playing = spotify.play(cmd)
        if playing:
            print("Playing:", playing)
        else:
            print(f"Couldn't find anything for {cmd.query!r}")
            play_sound(SoundParams.get().error)
    elif cmd.action == "pause":
        spotify.pause()
        print("Paused")
    elif cmd.action == "resume":
        spotify.resume()
        print("Resumed")
    elif cmd.action == "next":
        spotify.next_track()
        print("Next track")
    elif cmd.action == "previous":
        spotify.previous_track()
        print("Previous track")
    elif cmd.action in ("volume_up", "volume_down", "volume_set"):
        # old_volume is what it was before we turned the music down to listen
        current = old_volume if old_volume is not None else (spotify.get_volume() or 50)
        if cmd.action == "volume_up":
            new = current + SpotifyParams.get().volume_step
        elif cmd.action == "volume_down":
            new = current - SpotifyParams.get().volume_step
        else:
            new = cmd.value
        spotify.set_volume(new)
        print(f"Volume: {max(0, min(100, new))}%")
        return True
    else:
        print("Sorry, I don't know that command.")
        play_sound(SoundParams.get().error)
    return False


def main():
    listener = Listener()
    spotify.get_device_id()  # make sure Spotify is open & logged in before we start
    listener.mic.start()
    print("\nReady! Say 'Hey Jarvis' (Ctrl+C to stop)")

    old_volume = None
    try:
        while True:
            listener.wait_for_wakeword()
            play_sound(SoundParams.get().heard)
            old_volume = spotify.duck()
            print("\nListening for a command...")

            audio = listener.record_command()
            volume_changed = False
            if audio is None:
                print("Didn't hear a command.")
            else:
                text = listener.transcribe(audio)
                cmd = parse(text)
                details = "" if cmd.value is None else cmd.value
                if cmd.artist:
                    details = f"{cmd.value} by {cmd.artist}"
                print(f"You said: {text!r} -> {cmd.action} {details}")
                try:
                    volume_changed = run_command(cmd, old_volume)
                except Exception as e:  # e.g. network hiccup - don't crash Jarvis
                    print("Spotify error:", e)
                    play_sound(SoundParams.get().error)

            if not volume_changed:
                spotify.restore(old_volume)
            old_volume = None
            listener.mic.clear()  # ignore audio from while we were busy
            print("Say 'Hey Jarvis'...")
    except KeyboardInterrupt:
        print("\nBye!")
    finally:
        spotify.restore(old_volume)  # don't leave the music turned down
        listener.mic.stop()


if __name__ == "__main__":
    main()
