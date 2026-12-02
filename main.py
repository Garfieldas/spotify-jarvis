from dotenv import load_dotenv
import os
from typing import Optional
import openwakeword.utils
from openwakeword.model import Model

load_dotenv()
SPOTIFY_CLIENT_ID: Optional[str] = os.getenv("SPOTIFY_CLIENT_ID", None)
SPOTIFY_CLIENT_SECRET: Optional[str] = os.getenv("SPOTIFY_CLIENT_SECRET", None)
SPOTIFY_REDIRECT_URI: Optional[str] = os.getenv("SPOTIFY_REDIRECT_URI", None)

openwakeword.utils.download_models(model_names=["hey_jarvis"])
model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")

def main():
    pass

if __name__ == "__main__":
    main()