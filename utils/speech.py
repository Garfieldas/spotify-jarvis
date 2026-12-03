"""Recording a spoken command and turning it into text."""

import queue
from typing import Optional

import numpy as np
from faster_whisper import WhisperModel
from openwakeword.vad import VAD

from .audio import boost, clear_microphone, play_sound, read_chunk
from .config import AudioParams, RecordingParams, SoundParams, WhisperParams


def load_vad() -> VAD:
    """Voice activity detector: tells speech apart from silence."""
    return VAD()


def load_whisper_model() -> WhisperModel:
    params = WhisperParams.get()
    return WhisperModel(params.model_name, device=params.device, compute_type=params.compute_type)


def is_speech(vad: VAD, chunk: np.ndarray) -> bool:
    params = RecordingParams.get()
    return vad.predict(boost(chunk), frame_size=params.vad_frame_size) >= params.speech_probability


def record_command(vad: VAD, audio_queue: queue.Queue) -> Optional[np.ndarray]:
    """Record until you stop talking. Returns None if you said nothing."""
    params = RecordingParams.get()
    step = AudioParams.get().chunk_seconds
    vad.reset_states()
    chunks = []
    speech_started = False
    silence = 0.0
    elapsed = 0.0

    while elapsed < params.max_seconds:
        chunk = read_chunk(audio_queue)
        chunks.append(chunk)
        elapsed += step

        if is_speech(vad, chunk):
            speech_started = True
            silence = 0.0
        elif speech_started:
            silence += step
            if silence >= params.end_silence:
                break
        elif elapsed >= params.no_speech_timeout:
            return None

    return np.concatenate(chunks) if speech_started else None


def normalize(audio: np.ndarray) -> np.ndarray:
    """Convert to float and make quiet recordings louder."""
    x = audio.astype(np.float32) / 32768.0
    peak = float(np.max(np.abs(x)))
    return x * (0.9 / peak) if peak > 0.001 else x


def transcribe(whisper: WhisperModel, audio: np.ndarray, hint: Optional[str] = None) -> str:
    params = WhisperParams.get()
    segments, info = whisper.transcribe(
        normalize(audio),
        language="en",
        beam_size=params.beam_size,
        initial_prompt=hint or params.command_hint,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    return " ".join(segment.text for segment in segments).strip()


def listen(whisper: WhisperModel, vad: VAD, audio_queue: queue.Queue, hint: Optional[str] = None) -> str:
    """Record and transcribe one reply. Returns "" if nothing was said."""
    clear_microphone(audio_queue)
    play_sound(SoundParams.get().heard)
    audio = record_command(vad, audio_queue)
    return transcribe(whisper, audio, hint) if audio is not None else ""
