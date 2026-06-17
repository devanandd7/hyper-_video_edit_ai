"""
Audio Seeder — Ek baar audio library seed karo
- audio_library/ ke SAARE files ko analyze karke ChromaDB mein store
- YEH SCRIPT ONLY ONCE CHALEGI (developer chalayega)
- Already seeded files SKIP karo (ChromaDB mein ID check)
- Steps:
    1. Audio files list karo
    2. Har file → tagger.py se Schema 2 JSON lo (deep analysis)
    3. Har SEGMENT ko alag ChromaDB document store karo
    4. Document text = description + literal_subject + genre + scene_types
    5. ID format: "filename__label"
    6. Summary print karo
- Daily rate-limit tracker: breaks used → 24h rest if quota exceeded
"""

import os
import glob
import json
import time
from pathlib import Path
from chroma_module.db import get_chroma_collection
from audio_module.tagger import tag_audio_file, RateLimitExhausted
from config import AUDIO_LIBRARY_PATH, MAX_DAILY_BREAKS, DAILY_TRACKER_FILE

# Supported audio formats
AUDIO_EXTENSIONS = {".mp3", ".wav", ".aac", ".flac", ".m4a", ".ogg", ".wma"}

# Global state to track currently processing file and rate limits
CURRENT_PROCESSING_FILE = None
SEEDER_STATUS_MSG = "Idle"
SEEDER_IS_RESTING = False
REST_UNTIL = 0

def update_seeder_status(msg: str):
    global SEEDER_STATUS_MSG
    SEEDER_STATUS_MSG = msg

def _list_audio_files(library_path: str) -> list[str]:
    """Audio library ke saare supported files list karo."""
    files = []
    for ext in AUDIO_EXTENSIONS:
        pattern = os.path.join(library_path, f"*{ext}")
        files.extend(glob.glob(pattern))
        pattern_upper = os.path.join(library_path, f"*{ext.upper()}")
        files.extend(glob.glob(pattern_upper))
    files = sorted(set(files))
    print(f"[SEEDER] Found {len(files)} audio files in library")
    return files


def _segment_already_seeded(collection, doc_id: str) -> bool:
    """Check karo ke yeh segment already ChromaDB mein hai ke nahi."""
    try:
        result = collection.get(ids=[doc_id])
        return len(result["ids"]) > 0
    except Exception:
        return False


# ────────────────────────────────────────────────────────────
# DAILY RATE-LIMIT TRACKER (24h break system)
# ────────────────────────────────────────────────────────────

def _check_daily_tracker() -> dict:
    """Read or create daily tracker. Auto-resets if date changed. Returns tracker dict."""
    today = time.strftime("%Y-%m-%d")
    p = Path(DAILY_TRACKER_FILE)
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    else:
        data = {}
    
    # Reset if new day and no active 24h rest
    if data.get("date") != today:
        rest_until = data.get("rest_until", 0)
        if rest_until > 0 and time.time() < rest_until:
            # Still in 24h break — keep it
            pass
        else:
            data = {"date": today, "breaks_used": 0, "rest_until": 0}
    
    if "date" not in data:
        data["date"] = today
    if "breaks_used" not in data:
        data["breaks_used"] = 0
    if "rest_until" not in data:
        data["rest_until"] = 0
    
    return data


def _save_daily_tracker(data: dict):
    """Persist daily tracker to JSON file."""
    try:
        p = Path(DAILY_TRACKER_FILE)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[SEEDER] ⚠️ Could not save daily tracker: {e}")


def _increment_daily_break() -> int:
    """Increment break counter. If MAX_DAILY_BREAKS reached, set 24h rest_until.
    Returns: 0 = ok to continue after break, 1 = 24h rest triggered"""
    tracker = _check_daily_tracker()
    tracker["breaks_used"] = tracker.get("breaks_used", 0) + 1
    
    if tracker["breaks_used"] >= MAX_DAILY_BREAKS:
        tracker["rest_until"] = time.time() + 86400  # 24 hours
        _save_daily_tracker(tracker)
        global REST_UNTIL, SEEDER_STATUS_MSG, SEEDER_IS_RESTING
        REST_UNTIL = tracker["rest_until"]
        SEEDER_IS_RESTING = True
        SEEDER_STATUS_MSG = "🛑 24h rest — daily quota reached"
        print("[SEEDER] 🛑 DAILY QUOTA EXCEEDED! Taking 24-hour rest.")
        print(f"[SEEDER] Rest until: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(REST_UNTIL))}")
        return 1
    
    _save_daily_tracker(tracker)
    return 0


def _is_24h_rest_active() -> bool:
    """Check if 24-hour rest is currently active."""
    tracker = _check_daily_tracker()
    rest_until = tracker.get("rest_until", 0)
    if rest_until > 0 and time.time() < rest_until:
        return True
    return False


# ────────────────────────────────────────────────────────────
# CHROMADB STORAGE
# ────────────────────────────────────────────────────────────

def _store_segment(collection, filename: str, segment: dict):
    """Ek segment ko ChromaDB mein store karo — deep fields included."""
    label = segment["label"]
    doc_id = f"{filename}__{label}"

    # Deep fields
    literal_subject = segment.get("literal_subject", "")
    genre_list = segment.get("genre", [])
    genre_str = " ".join(genre_list) if isinstance(genre_list, list) else str(genre_list)
    acoustic = segment.get("acoustic_properties", {})
    
    # Build searchable text: literal_subject + genre + description + scene types
    scene_types_str = " ".join(segment.get("suggested_scene_types", []))
    search_text = f"{literal_subject} {genre_str} {segment['description']} {scene_types_str}"

    # Metadata for result display (rich)
    metadata = {
        "filename": filename,
        "label": label,
        "start_sec": segment["start_sec"],
        "end_sec": segment["end_sec"],
        "energy": segment["energy"],
        "description": segment["description"],
        "scene_types": scene_types_str,
        "literal_subject": literal_subject,
        "genre": genre_str,
        "acoustic_texture": acoustic.get("texture", ""),
        "acoustic_spatial": acoustic.get("spatial", ""),
        "acoustic_frequency": acoustic.get("frequency", ""),
    }

    collection.add(
        ids=[doc_id],
        documents=[search_text],
        metadatas=[metadata],
    )

    print(f"  ✅ Stored: {doc_id} | subject: {literal_subject} | genre: {genre_str}")


# ────────────────────────────────────────────────────────────
# MAIN SEEDER
# ────────────────────────────────────────────────────────────

def seed_audio_library():
    """
    MAIN SEEDER FUNCTION.
    audio_library/ ke saare files process karo aur ChromaDB mein store karo.
    Implements daily rate-limit tracker with 24h break support.
    """
    global CURRENT_PROCESSING_FILE, SEEDER_IS_RESTING, REST_UNTIL, SEEDER_STATUS_MSG
    
    # ── Check 24h break FIRST ──
    if _is_24h_rest_active():
        tracker = _check_daily_tracker()
        rest_until_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(tracker["rest_until"]))
        print(f"\n[SEEDER] 🛑 Cannot start — 24-hour rest active until {rest_until_str}")
        SEEDER_STATUS_MSG = f"🛑 24h rest until {rest_until_str}"
        SEEDER_IS_RESTING = True
        REST_UNTIL = tracker["rest_until"]
        print("="*60 + "\n")
        return
    
    print("\n" + "="*60)
    print("[SEEDER] 🌱 Starting audio library seeding...")
    print(f"[SEEDER] Daily breaks used: {_check_daily_tracker()['breaks_used']}/{MAX_DAILY_BREAKS}")
    print("="*60)

    # Step 1: Get ChromaDB collection
    collection = get_chroma_collection()

    # Step 2: List all audio files
    audio_files = _list_audio_files(AUDIO_LIBRARY_PATH)

    if not audio_files:
        print("[SEEDER] ⚠️ No audio files found in audio_library/ folder.")
        print("[SEEDER] Please add .mp3/.wav files and try again.")
        return

    total_stored = 0
    files_processed = 0
    files_skipped = 0
    daily_breaks_today = _check_daily_tracker()["breaks_used"]

    # Step 3: Process each file
    file_idx = 0
    while file_idx < len(audio_files):
        audio_path = audio_files[file_idx]
        filename = os.path.basename(audio_path)

        # Check if already seeded
        try:
            collection_data = collection.get(where={"filename": filename})
            existing_ids = set(collection_data.get("ids", []))
        except Exception:
            existing_ids = set()

        file_segments_exist = any(
            eid.startswith(f"{filename}__") for eid in existing_ids
        )

        if file_segments_exist:
            files_skipped += 1
            file_idx += 1
            continue

        print(f"\n[SEEDER] Processing: {filename}")
        CURRENT_PROCESSING_FILE = filename
        SEEDER_STATUS_MSG = "Starting analysis..."
        
        # Analyze with Gemini
        try:
            analysis = tag_audio_file(audio_path, status_cb=update_seeder_status)
        except RateLimitExhausted:
            # All models 429'd → increment daily break counter
            daily_breaks_today += 1
            
            # Check if 24h break should trigger
            if _increment_daily_break() == 1:
                # 24h rest triggered — STOP completely
                CURRENT_PROCESSING_FILE = None
                print("[SEEDER] 🛑 Stopping seeder — 24h rest active.")
                break
            
            # Otherwise, take the configured short break (REST_DURATION_MIN)
            from config import REST_DURATION_MIN
            rest_seconds = REST_DURATION_MIN * 60
            SEEDER_IS_RESTING = True
            REST_UNTIL = time.time() + rest_seconds
            SEEDER_STATUS_MSG = f"💤 API limit — resting {REST_DURATION_MIN} min (break {daily_breaks_today}/{MAX_DAILY_BREAKS})"
            print(f"[SEEDER] 💤 All models exhausted! Resting {REST_DURATION_MIN} min...")
            print(f"[SEEDER] Daily breaks: {daily_breaks_today}/{MAX_DAILY_BREAKS}")
            time.sleep(rest_seconds)
            SEEDER_IS_RESTING = False
            REST_UNTIL = 0
            # Do NOT increment file_idx — retry same file
            continue
        except Exception as e:
            print(f"[SEEDER] ❌ Failed to analyze {filename}: {e}")
            CURRENT_PROCESSING_FILE = None
            SEEDER_STATUS_MSG = "Error"
            file_idx += 1
            continue

        # Store each segment
        SEEDER_STATUS_MSG = "Saving to Database..."
        for segment in analysis.get("segments", []):
            try:
                _store_segment(collection, filename, segment)
                total_stored += 1
            except Exception as e:
                print(f"[SEEDER] ❌ Failed to store segment {segment.get('label', '?')}: {e}")

        files_processed += 1
        CURRENT_PROCESSING_FILE = None
        SEEDER_STATUS_MSG = "Idle"
        file_idx += 1

    # Step 4: Print summary
    print("\n" + "="*60)
    print("[SEEDER] 📊 SEEDING SUMMARY")
    print(f"  Files processed: {files_processed}")
    print(f"  Files skipped (already seeded): {files_skipped}")
    print(f"  Total segments stored: {total_stored}")
    print(f"  Total documents in DB: {collection.count()}")
    tracker = _check_daily_tracker()
    print(f"  Daily breaks used: {tracker['breaks_used']}/{MAX_DAILY_BREAKS}")
    if tracker.get("rest_until", 0) > time.time():
        rest_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(tracker["rest_until"]))
        print(f"  ⚠️ 24h rest active until: {rest_str}")
    print("="*60 + "\n")
