"""Microphone, 'Hey Jarvis' wake word, recording a command, and Whisper."""

import queue
import subprocess
from typing import Optional

import numpy as np
import sounddevice as sd
import openwakeword.utils
from faster_whisper import WhisperModel
from openwakeword.model import Model
from openwakeword.vad import VAD

from .config import AudioParams, RecordingParams, WakeWordParams, WhisperParams


def play_sound(path: str):
    """Play a macOS sound without waiting for it to finish."""
    subprocess.Popen(["afplay", path])


def boost(audio: np.ndarray) -> np.ndarray:
    """Make quiet audio louder; loud parts get rounded off instead of distorting."""
    x = audio.astype(np.float32) / 32768.0
    return (np.tanh(x * AudioParams.get().gain) * 32767).astype(np.int16)


class Microphone:
    """Keeps the mic open and collects audio in a queue, so nothing gets lost
    while Jarvis is busy (e.g. talking to Spotify)."""

    def __init__(self):
        audio = AudioParams.get()
        self._queue: "queue.Queue[np.ndarray]" = queue.Queue()
        self._stream = sd.InputStream(samplerate=audio.sample_rate, channels=1, dtype="int16",
                                      blocksize=audio.chunk, callback=self._callback)

    def _callback(self, indata, frames, time_info, status):
        self._queue.put(indata[:, 0].copy())

    def start(self):
        self._stream.start()

    def stop(self):
        self._stream.stop()
        self._stream.close()

    def read(self) -> np.ndarray:
        """Next 80 ms of audio (waits if needed)."""
        return self._queue.get()

    def clear(self):
        """Throw away audio that piled up (e.g. while transcribing)."""
        while not self._queue.empty():
            self._queue.get_nowait()


class Listener:
    def __init__(self):
        self.wake = WakeWordParams.get()
        self.rec = RecordingParams.get()
        self.whisper_params = WhisperParams.get()
        self.audio = AudioParams.get()

        print("Loading wake-word model...")
        openwakeword.utils.download_models(model_names=[self.wake.model_name])
        self.wakeword = Model(wakeword_models=[self.wake.model_name], inference_framework="onnx")
        self.vad = VAD()

        print(f"Loading Whisper model '{self.whisper_params.model_name}'...")
        self.whisper = WhisperModel(self.whisper_params.model_name,
                                    device=self.whisper_params.device,
                                    compute_type=self.whisper_params.compute_type)
        self.mic = Microphone()

    def wait_for_wakeword(self):
        """Block until 'Hey Jarvis' is heard."""
        recent = []
        while True:
            scores = self.wakeword.predict(boost(self.mic.read()))
            recent = (recent + [scores[self.wake.model_name]])[-self.wake.confirm_window:]
            if sum(1 for s in recent if s >= self.wake.threshold) >= self.wake.confirm_hits:
                self.wakeword.reset()
                return

    def record_command(self) -> Optional[np.ndarray]:
        """Record until you stop talking. Returns None if you said nothing."""
        self.vad.reset_states()
        chunks = []
        speech_started = False
        silence = 0.0
        elapsed = 0.0
        step = self.audio.chunk_seconds

        while elapsed < self.rec.max_seconds:
            chunk = self.mic.read()
            chunks.append(chunk)
            elapsed += step

            probability = self.vad.predict(boost(chunk), frame_size=self.rec.vad_frame_size)
            if probability >= self.rec.speech_probability:
                speech_started = True
                silence = 0.0
            elif speech_started:
                silence += step
                if silence >= self.rec.end_silence:
                    break
            elif elapsed >= self.rec.no_speech_timeout:
                return None

        return np.concatenate(chunks) if speech_started else None

    def transcribe(self, audio: np.ndarray) -> str:
        """int16 audio -> text."""
        x = audio.astype(np.float32) / 32768.0
        peak = float(np.max(np.abs(x)))
        if peak > 0.001:
            x = x * (0.9 / peak)  # make quiet recordings louder
        segments, _info = self.whisper.transcribe(
            x,
            language="en",
            beam_size=self.whisper_params.beam_size,
            initial_prompt=self.whisper_params.command_hint,
            vad_filter=True,
            condition_on_previous_text=False,
        )
        return " ".join(segment.text for segment in segments).strip()
