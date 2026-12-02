import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

SAMPLE_RATE = 16000
SECONDS = 6       

MODEL_NAME = "small.en"

COMMAND_HINT = (
    "Voice commands for Spotify: play, pause, resume, next, previous, "
    "volume up, volume down, volume 50."
)


def record_audio(seconds: int = SECONDS):
    """Record from the default microphone and return a flat float32 array."""
    print(f"Speak now! Recording for {seconds} seconds...")
    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                   channels=1, dtype="float32")
    sd.wait()
    print("Done recording.")
    return audio.flatten() 


def normalize(audio):
    """Make quiet recordings louder, so Whisper can hear them better."""
    peak = float(np.max(np.abs(audio)))
    print(f"Mic level (peak): {peak:.3f}  (good: 0.1-0.9, below 0.02 = too quiet)")
    if peak < 0.001:
        return audio
    return audio * (0.9 / peak)


def transcribe(model: WhisperModel, audio) -> str:
    """Turn recorded audio into text."""
    segments, _info = model.transcribe(
        normalize(audio),
        language="en",
        beam_size=5,
        initial_prompt=COMMAND_HINT,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    return " ".join(segment.text for segment in segments).strip()


if __name__ == "__main__":
    print(f"Microphone: {sd.query_devices(kind='input')['name']}")
    print(f"Loading Whisper model '{MODEL_NAME}' (first time downloads it)...")
    model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8")

    audio = record_audio()
    print("Transcribing...")
    text = transcribe(model, audio)
    print("You said:", repr(text))
