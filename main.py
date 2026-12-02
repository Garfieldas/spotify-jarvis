"""Jarvis: say 'Hey Jarvis' and then a command to control Spotify. Run with: python main.py"""

from utils import spotify_control as spotify
from utils.actions import run_action
from utils.audio import clear_microphone, play_sound, start_microphone, stop_microphone
from utils.commands import Command, parse
from utils.config import SoundParams
from utils.speech import load_vad, load_whisper_model, record_command, transcribe
from utils.wakeword import load_wakeword_model, wait_for_wakeword


def describe(cmd: Command) -> str:
    if cmd.artist:
        return f"{cmd.action} {cmd.value} by {cmd.artist}"
    if cmd.value is None:
        return cmd.action
    return f"{cmd.action} {cmd.value}"


def handle_command(whisper, vad, audio_queue):
    """Record one command after 'Hey Jarvis' and run it."""
    old_volume = spotify.duck()
    print("\nListening for a command...")
    audio = record_command(vad, audio_queue)
    spotify.restore(old_volume)

    if audio is None:
        print("Didn't hear a command.")
        return

    text = transcribe(whisper, audio)
    cmd = parse(text)
    print(f"You said: {text!r} -> {describe(cmd)}")
    try:
        run_action(cmd)
    except Exception as error:
        print("Spotify error:", error)
        play_sound(SoundParams.get().error)


def main():
    print("Loading models...")
    wakeword_model = load_wakeword_model()
    vad = load_vad()
    whisper = load_whisper_model()
    spotify.get_device_id()

    stream, audio_queue = start_microphone()
    play_sound(SoundParams.get().startup)
    print("\nReady! Say 'Hey Jarvis' (Ctrl+C to stop)")
    try:
        while True:
            wait_for_wakeword(wakeword_model, audio_queue)
            play_sound(SoundParams.get().heard)
            handle_command(whisper, vad, audio_queue)
            clear_microphone(audio_queue)
            print("Say 'Hey Jarvis'...")
    except KeyboardInterrupt:
        print("\nBye!")
    finally:
        stop_microphone(stream)


if __name__ == "__main__":
    main()
