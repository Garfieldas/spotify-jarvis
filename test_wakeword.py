import subprocess
import time

import numpy as np
import sounddevice as sd
import openwakeword.utils
from openwakeword.model import Model

from test_spotify import sp

SAMPLE_RATE = 16000
CHUNK = 1280
THRESHOLD = 0.15  # very sensitive, so it hears you quietly over music...
CONFIRM_HITS = 2  # ...but needs this many hits close together, to avoid false triggers
CONFIRM_WINDOW = 6  # within this many chunks (6 x 80 ms = ~0.5 s)
COOLDOWN = 2.0    # seconds the music stays quiet after "Hey Jarvis"
GAIN = 3.0        # boost quiet mic audio before checking it (1.0 = no boost)
DUCK_VOLUME = 20  # Spotify volume (%) while Jarvis is listening to you
BEEP_SOUND = "/System/Library/Sounds/Tink.aiff"


def boost(audio: np.ndarray) -> np.ndarray:
    """Make the mic louder. Loud parts (music) are rounded off smoothly
    (tanh) instead of hard-clipped, so they don't distort and drown you out."""
    x = audio.astype(np.float32) / 32768.0
    louder = np.tanh(x * GAIN)
    return (louder * 32767).astype(np.int16)


def beep():
    """Play a short 'I heard you' sound (doesn't wait for it to finish)."""
    subprocess.Popen(["afplay", BEEP_SOUND])


def duck_spotify():
    """Turn Spotify down so it can hear you. Returns the old volume (or None)."""
    try:
        playback = sp.current_playback()
        if not playback or not playback["is_playing"]:
            return None
        old_volume = playback["device"]["volume_percent"]
        if old_volume > DUCK_VOLUME:
            sp.volume(DUCK_VOLUME)
        return old_volume
    except Exception as e:
        print("Couldn't lower Spotify volume:", e)
        return None


def restore_spotify(old_volume):
    """Put Spotify's volume back to what it was before ducking."""
    if old_volume is None:
        return
    try:
        sp.volume(old_volume)
    except Exception as e:
        print("Couldn't restore Spotify volume:", e)


def load_wakeword_model() -> Model:
    """Download (first time only) and load the 'Hey Jarvis' model."""
    openwakeword.utils.download_models(model_names=["hey_jarvis"])
    return Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")


def listen_for_wakeword(model: Model, stream: sd.InputStream) -> float:
    """Block until 'Hey Jarvis' is heard. Returns the best detection score."""
    recent = []  # scores of the last CONFIRM_WINDOW chunks
    while True:
        audio, _overflowed = stream.read(CHUNK)
        scores = model.predict(boost(audio.flatten()))
        recent.append(scores["hey_jarvis"])
        recent = recent[-CONFIRM_WINDOW:]

        hits = sum(1 for s in recent if s >= THRESHOLD)
        if hits >= CONFIRM_HITS:
            model.reset()
            return max(recent)


if __name__ == "__main__":
    print(f"Microphone: {sd.query_devices(kind='input')['name']}")
    print("Loading wake-word model...")
    model = load_wakeword_model()

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                        dtype="int16", blocksize=CHUNK) as stream:
        print("Listening... say 'Hey Jarvis' (Ctrl+C to stop)")
        try:
            while True:
                score = listen_for_wakeword(model, stream)
                beep()
                old_volume = duck_spotify()
                print(f"Wake word detected! (score {score:.2f})")

                time.sleep(COOLDOWN)

                restore_spotify(old_volume)
                stream.read(stream.read_available)
                print("Listening again...")
        except KeyboardInterrupt:
            print("\nStopped.")
