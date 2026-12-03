"""Microphone input and feedback sounds."""

import queue
import subprocess

import numpy as np
import sounddevice as sd

from .config import AudioParams, SoundParams, VoiceParams


def start_microphone() -> tuple[sd.InputStream, queue.Queue]:
    """Open the mic. Audio keeps arriving in the returned queue, so nothing is lost while Jarvis is busy."""
    params = AudioParams.get()
    audio_queue = queue.Queue()

    def on_audio(indata, frames, time_info, status):
        audio_queue.put(indata[:, 0].copy())

    stream = sd.InputStream(samplerate=params.sample_rate, channels=1, dtype="int16",
                            blocksize=params.chunk, callback=on_audio)
    stream.start()
    return stream, audio_queue


def read_chunk(audio_queue: queue.Queue) -> np.ndarray:
    """Wait for the next chunk of audio."""
    return audio_queue.get()


def clear_microphone(audio_queue: queue.Queue):
    """Throw away audio that piled up while Jarvis was busy."""
    while not audio_queue.empty():
        audio_queue.get_nowait()


def stop_microphone(stream: sd.InputStream):
    stream.stop()
    stream.close()


def boost(audio: np.ndarray) -> np.ndarray:
    """Make quiet audio louder; loud parts are rounded off instead of distorting."""
    x = audio.astype(np.float32) / 32768.0
    return (np.tanh(x * AudioParams.get().gain) * 32767).astype(np.int16)


def play_sound(file_name: str):
    """Play a sound from the sounds folder without waiting for it to finish."""
    subprocess.Popen(["afplay", f"{SoundParams.get().DEFAULT_PATH}/{file_name}"])


def speak(text: str):
    """Say text out loud in Jarvis's voice and wait until he is done."""
    params = VoiceParams.get()
    subprocess.run(["say", "-v", params.voice, "-r", str(params.rate), text])
