import os
from pathlib import Path
from dotenv import load_dotenv

# ============================================================
# 📂 .env file load karo (override=True — .env always wins)
# ============================================================
# Pehle .env file dhundho project root mein
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    load_dotenv(dotenv_path=_env_path, override=True)
else:
    load_dotenv(override=True)  # fallback to CWD

# ============================================================
# 🔐 API Keys aur Model Settings
# ============================================================
# Priority: .env file > shell environment > default
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Model: sirf .env se uthao, koi hardcoded fallback nahi
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "").strip()

# ============================================================
# 📁 Sabhi Folder Paths
# ============================================================
AUDIO_LIBRARY_PATH = os.environ.get("AUDIO_LIBRARY_PATH", "./audio_library")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "./output")
TEMP_PATH = os.environ.get("TEMP_PATH", "./temp")
CHROMA_DB_PATH = os.environ.get("CHROMA_DB_PATH", "./chroma_store")

# ============================================================
# 🗄️ ChromaDB Settings
# ============================================================
AUDIO_COLLECTION_NAME = "sound_effects"

# ============================================================
# 🎞️ Video Compression Settings (upload se pehle compress karo)
# ============================================================
VIDEO_COMPRESS_ENABLED = True       # Compression ON/OFF
VIDEO_MAX_WIDTH = 720               # Max width in pixels (720p)
VIDEO_MAX_HEIGHT = 480              # Max height in pixels
VIDEO_FPS = 24                      # Frame rate after compression
VIDEO_BITRATE = "800k"              # Video bitrate (low = small file)
VIDEO_AUDIO_BITRATE = "64k"         # Audio bitrate
VIDEO_CRF = 28                      # Quality (18=best, 28=good balance, 35=worst)
VIDEO_COMPRESSED_DIR = "./temp_compressed"  # Compressed files temp folder

# ============================================================
# 🔄 Retry & Rate Limit Settings (Gemini API handling)
# ============================================================
MAX_RETRY = int(os.environ.get("MAX_RETRY", 3))
MAX_MODEL_RETRIES = int(os.environ.get("MAX_MODEL_RETRIES", 3))  # Max 429 attempts per model before fallback
REST_DURATION_MIN = int(os.environ.get("REST_DURATION_MIN", 5))   # Minutes to pause after 429 exhaustion
MAX_DAILY_BREAKS = int(os.environ.get("MAX_DAILY_BREAKS", 3))    # Max short breaks per day before taking 24h rest
DAILY_TRACKER_FILE = os.environ.get("DAILY_TRACKER_FILE", "temp/daily_tracker.json")

# ⏰ Scheduled Seed Time (HH:MM format, 24h)
# Audio auto-analysis will ONLY run at this time daily (low-traffic hours)
SEED_SCHEDULE_HOUR = int(os.environ.get("SEED_SCHEDULE_HOUR", 23))
SEED_SCHEDULE_MINUTE = int(os.environ.get("SEED_SCHEDULE_MINUTE", 58))

VIDEO_UPLOAD_TIMEOUT = 90          # Gemini file upload timeout in seconds
VIDEO_ANALYSIS_TIMEOUT = 300       # Gemini analysis request timeout in seconds (5 min for long videos)


def is_configured() -> bool:
    """Check karo ke API key set hai ke nahi."""
    return bool(GEMINI_API_KEY) and GEMINI_API_KEY != "your_gemini_api_key_here"


def reload_env():
    """.env file dobara load karo (runtime changes ke liye)."""
    load_dotenv(override=True)
    global GEMINI_API_KEY, GEMINI_MODEL, MAX_RETRY, MAX_MODEL_RETRIES, REST_DURATION_MIN, MAX_DAILY_BREAKS, DAILY_TRACKER_FILE, SEED_SCHEDULE_HOUR, SEED_SCHEDULE_MINUTE
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", GEMINI_API_KEY)
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", GEMINI_MODEL)
    MAX_RETRY = int(os.environ.get("MAX_RETRY", MAX_RETRY))
    MAX_MODEL_RETRIES = int(os.environ.get("MAX_MODEL_RETRIES", MAX_MODEL_RETRIES))
    REST_DURATION_MIN = int(os.environ.get("REST_DURATION_MIN", REST_DURATION_MIN))
    MAX_DAILY_BREAKS = int(os.environ.get("MAX_DAILY_BREAKS", MAX_DAILY_BREAKS))
    DAILY_TRACKER_FILE = os.environ.get("DAILY_TRACKER_FILE", DAILY_TRACKER_FILE)
    SEED_SCHEDULE_HOUR = int(os.environ.get("SEED_SCHEDULE_HOUR", SEED_SCHEDULE_HOUR))
    SEED_SCHEDULE_MINUTE = int(os.environ.get("SEED_SCHEDULE_MINUTE", SEED_SCHEDULE_MINUTE))
