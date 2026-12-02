import subprocess
import time

import numpy as np
import sounddevice as sd
import openwakeword.utils
from openwakeword.model import Model

from test_spotify import sp  # the logged-in Spotify client

SAMPLE_RATE = 16000
CHUNK = 1280
THRESHOLD = 0.3   # lower = triggers more easily
COOLDOWN = 2.0    # seconds the music stays quiet after "Hey Jarvis"
GAIN = 4.0        # boost quiet mic audio before checking it (1.0 = no boost)
DUCK_VOLUME = 20  # Spotify volume (%) while Jarvis is listening to you
BEEP_SOUND = "/System/Library/Sounds/Tink.aiff"


def boost(audio: np.ndarray) -> np.ndarray:
    """Make the mic louder, without overflowing the int16 range."""
    louder = audio.astype(np.float32) * GAIN
    return np.clip(louder, -32768, 32767).astype(np.int16)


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
    """Block until 'Hey Jarvis' is heard. Returns the detection score."""
    while True:
        audio, _overflowed = stream.read(CHUNK)
        scores = model.predict(boost(audio.flatten()))
        score = scores["hey_jarvis"]
        if score >= THRESHOLD:
            model.reset()
            return score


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

                time.sleep(COOLDOWN)  # later: record your command here

                restore_spotify(old_volume)
                stream.read(stream.read_available)  # drop audio from the pause
                print("Listening again...")
        except KeyboardInterrupt:
            print("\nStopped.")
