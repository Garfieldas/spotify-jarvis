"""'Hey Jarvis' wake word detection."""

import queue

import openwakeword.utils
from openwakeword.model import Model

from .audio import boost, read_chunk
from .config import WakeWordParams


def load_wakeword_model() -> Model:
    """Download the model the first time, then load it."""
    params = WakeWordParams.get()
    openwakeword.utils.download_models(model_names=[params.model_name])
    return Model(wakeword_models=[params.model_name], inference_framework="onnx")


def wait_for_wakeword(model: Model, audio_queue: queue.Queue):
    """Block until 'Hey Jarvis' is heard several times in a short window."""
    params = WakeWordParams.get()
    recent_scores = []
    while True:
        scores = model.predict(boost(read_chunk(audio_queue)))
        recent_scores = (recent_scores + [scores[params.model_name]])[-params.confirm_window:]
        hits = sum(1 for score in recent_scores if score >= params.threshold)
        if hits >= params.confirm_hits:
            model.reset()
            return
