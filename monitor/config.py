import os
from django.conf import settings

FFMPEG_BIN = os.environ.get(
    "FFMPEG_BIN",
    r"C:\ffmpeg\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe"  # default fallback
)

DEFAULT_STREAM_URL = os.environ.get(
    'MONITOR_DEFAULT_STREAM_URL',
    ''
)

# Directory for 1-minute audio chunks
CHUNKS_DIR = settings.CHUNKS_DIR

# === API Keys 
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.environ.get(
    "OPENROUTER_MODEL",
    "mistralai/mistral-7b-instruct:free",
)
OPENROUTER_BASE_URL = os.environ.get(
    "OPENROUTER_BASE_URL",
    "https://openrouter.ai/api/v1",
)