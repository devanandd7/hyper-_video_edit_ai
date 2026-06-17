"""
🎬 AI Video Editor — FastAPI Backend
All AI features via REST API. UI is served from index.html (pure HTML/JS).

Run: python app.py
"""

import os
import sys
import io
import subprocess
import base64
import time
import json
import shutil
from pathlib import Path
from typing import Optional, List

# Fix Windows terminal emoji encoding issue
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ── Load .env FIRST before anything else ──────────────────────
from dotenv import load_dotenv
_env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Request, Query
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# ============================================================
# 🚀 FastAPI App
# ============================================================
app = FastAPI(
    title="HyperEdit AI Backend",
    description="Gemini-powered AI Video Editor REST API",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent

# ============================================================
# 📁 Directory setup
# ============================================================
DIRS = {
    "audio_library": BASE_DIR / "audio_library",
    "output":         BASE_DIR / "output",
    "temp":           BASE_DIR / "temp",
    "temp_compressed":BASE_DIR / "temp_compressed",
    "thumbnails":     BASE_DIR / "temp" / "thumbnails",
}
for d in DIRS.values():
    d.mkdir(exist_ok=True, parents=True)


@app.on_event("startup")
def startup_event():
    from config import SEED_SCHEDULE_HOUR, SEED_SCHEDULE_MINUTE
    import threading
    def scheduled_seed_loop():
        """Auto-seed loop — runs ONLY at the scheduled time (daily), not continuously."""
        last_seed_date = ""
        while True:
            try:
                now = time.localtime()
                today = time.strftime("%Y-%m-%d")
                current_h, current_m = now.tm_hour, now.tm_min
                
                # Check if scheduled time has arrived (within a 2-min window)
                is_scheduled_time = (
                    current_h == SEED_SCHEDULE_HOUR and 
                    abs(current_m - SEED_SCHEDULE_MINUTE) <= 2
                )
                
                if is_scheduled_time and today != last_seed_date:
                    print(f"[SCHEDULED-SEED] Scheduled time reached ({SEED_SCHEDULE_HOUR:02d}:{SEED_SCHEDULE_MINUTE:02d}) — starting seed...")
                    from audio_module.seeder import seed_audio_library
                    seed_audio_library()
                    last_seed_date = today
                    print(f"[SCHEDULED-SEED] Done. Next seed tomorrow at {SEED_SCHEDULE_HOUR:02d}:{SEED_SCHEDULE_MINUTE:02d}")
                    
            except Exception as e:
                print(f"[SCHEDULED-SEED] Error: {e}")
            time.sleep(30)  # Check every 30 seconds

    threading.Thread(target=scheduled_seed_loop, daemon=True).start()
    print(f"[SCHEDULED-SEED] Background scheduled seeder started. Will run daily at {SEED_SCHEDULE_HOUR:02d}:{SEED_SCHEDULE_MINUTE:02d}")

# ============================================================
# 📁 DIRECTORIES
# ============================================================

# ============================================================
# 🔧 HELPERS
# ============================================================

def _reload_env():
    """Re-read .env so runtime key changes are picked up immediately."""
    load_dotenv(dotenv_path=_env_path, override=True)
    try:
        from config import reload_env
        reload_env()
    except Exception:
        pass


def _get_api_key() -> str:
    _reload_env()
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _get_model() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()


def _parse_timestamp(ts: str) -> int:
    parts = ts.strip().split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return 0


def _seconds_to_timestamp(sec: int) -> str:
    return f"{sec // 60:02d}:{sec % 60:02d}"


_CACHE_FILE = Path("temp") / "duration_cache.json"

def _load_duration_cache():
    if _CACHE_FILE.exists():
        try:
            with open(_CACHE_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def _save_duration_cache(cache: dict):
    try:
        _CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_CACHE_FILE, "w") as f:
            json.dump(cache, f)
    except Exception:
        pass

_MEDIA_DURATION_CACHE = _load_duration_cache()

def _get_video_duration(video_path: str) -> int:
    try:
        stat = os.stat(video_path)
        cache_key = f"{video_path}_{stat.st_mtime}_{stat.st_size}"
        if cache_key in _MEDIA_DURATION_CACHE:
            return _MEDIA_DURATION_CACHE[cache_key]
    except Exception:
        pass

    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    dur = 0
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if result.returncode == 0 and result.stdout.strip():
            dur = int(float(result.stdout.strip()))
    except Exception:
        pass
        
    try:
        _MEDIA_DURATION_CACHE[cache_key] = dur
        _save_duration_cache(_MEDIA_DURATION_CACHE)
    except Exception:
        pass
        
    return dur


def _extract_frame_thumbnail(video_path: str, timestamp: str, output_path: str) -> Optional[str]:
    if os.path.exists(output_path):
        return output_path
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-ss", timestamp, "-i", video_path,
        "-vframes", "1", "-vf", "scale=240:135", "-q:v", "5", output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    if result.returncode == 0 and os.path.exists(output_path):
        return output_path
    return None


def _extract_waveform(video_path: str, output_path: str) -> Optional[str]:
    if os.path.exists(output_path):
        return output_path
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    # Generate waveform image from audio track
    cmd = [
        "ffmpeg", "-y", "-i", video_path,
        "-filter_complex", "aformat=channel_layouts=mono,compand,showwavespic=s=640x60:colors=white",
        "-frames:v", "1", output_path
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=30)
        if result.returncode == 0 and os.path.exists(output_path):
            return output_path
    except Exception:
        pass
    return None


def _encode_b64(image_path: str) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _thumb_dir(video_name: str) -> str:
    safe = "".join(c if c.isalnum() or c in ".-_" else "_" for c in video_name)
    d = str(DIRS["thumbnails"] / safe)
    os.makedirs(d, exist_ok=True)
    return d


# ============================================================
# 🌐 FRONTEND
# ============================================================

@app.get("/")
async def serve_frontend():
    return FileResponse(str(BASE_DIR / "index.html"))

app.mount("/static", StaticFiles(directory=str(BASE_DIR)), name="static")


# ============================================================
# 🔑 CONFIG  (reads .env automatically)
# ============================================================

@app.get("/api/config")
async def get_config():
    """Return current API config — always re-reads .env"""
    _reload_env()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model   = _get_model()
    ok      = bool(api_key) and api_key != "your_gemini_api_key_here"
    masked  = (api_key[:8] + "..." + api_key[-4:]) if ok and len(api_key) > 12 else ("****" if ok else "")
    
    # Rate-limit settings from config
    from config import MAX_MODEL_RETRIES, REST_DURATION_MIN, MAX_DAILY_BREAKS, SEED_SCHEDULE_HOUR, SEED_SCHEDULE_MINUTE
    
    # Read daily tracker for 24h break status
    daily_status = _get_daily_tracker_status()
    
    return {
        "is_configured": ok,
        "masked_key": masked,
        "model": model,
        "max_model_retries": MAX_MODEL_RETRIES,
        "rest_duration_min": REST_DURATION_MIN,
        "max_daily_breaks": MAX_DAILY_BREAKS,
        "seed_schedule_hour": SEED_SCHEDULE_HOUR,
        "seed_schedule_minute": SEED_SCHEDULE_MINUTE,
        "daily_breaks_used": daily_status.get("breaks_used", 0),
        "daily_rest_until": daily_status.get("rest_until", 0),
        "daily_date": daily_status.get("date", ""),
    }


@app.post("/api/config")
async def set_config(data: dict):
    """Override API key / model / rate-limit settings at runtime (also writes back to .env)"""
    changed = False
    if data.get("api_key"):
        os.environ["GEMINI_API_KEY"] = data["api_key"]
        _update_env_file("GEMINI_API_KEY", data["api_key"])
        changed = True
    if data.get("model"):
        os.environ["GEMINI_MODEL"] = data["model"].strip()
        _update_env_file("GEMINI_MODEL", data["model"].strip())
        changed = True
    if "max_model_retries" in data:
        val = str(data["max_model_retries"])
        os.environ["MAX_MODEL_RETRIES"] = val
        _update_env_file("MAX_MODEL_RETRIES", val)
        changed = True
    if "rest_duration_min" in data:
        val = str(data["rest_duration_min"])
        os.environ["REST_DURATION_MIN"] = val
        _update_env_file("REST_DURATION_MIN", val)
        changed = True
    if "max_daily_breaks" in data:
        val = str(data["max_daily_breaks"])
        os.environ["MAX_DAILY_BREAKS"] = val
        _update_env_file("MAX_DAILY_BREAKS", val)
        changed = True
    if "seed_schedule_hour" in data:
        val = str(data["seed_schedule_hour"])
        os.environ["SEED_SCHEDULE_HOUR"] = val
        _update_env_file("SEED_SCHEDULE_HOUR", val)
        changed = True
    if "seed_schedule_minute" in data:
        val = str(data["seed_schedule_minute"])
        os.environ["SEED_SCHEDULE_MINUTE"] = val
        _update_env_file("SEED_SCHEDULE_MINUTE", val)
        changed = True
    if changed:
        _reload_env()
    return {"success": True}


def _update_env_file(key: str, value: str):
    """Safely update or add a key in the .env file."""
    try:
        lines = _env_path.read_text(encoding="utf-8").splitlines() if _env_path.exists() else []
        found = False
        new_lines = []
        for line in lines:
            if line.startswith(f"{key}=") or line.startswith(f"{key} ="):
                new_lines.append(f"{key}={value}")
                found = True
            else:
                new_lines.append(line)
        if not found:
            new_lines.append(f"{key}={value}")
        _env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"[ENV] Could not write .env: {e}")


def _get_daily_tracker_status() -> dict:
    """Read daily tracker JSON — returns breaks_used, rest_until, date."""
    from config import DAILY_TRACKER_FILE
    try:
        p = Path(DAILY_TRACKER_FILE)
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            today = time.strftime("%Y-%m-%d")
            if data.get("date") != today:
                # New day — reset counter
                return {"date": today, "breaks_used": 0, "rest_until": 0}
            return data
    except Exception:
        pass
    return {"date": time.strftime("%Y-%m-%d"), "breaks_used": 0, "rest_until": 0}


# ============================================================
# 📊 DATABASE STATUS
# ============================================================

@app.get("/api/db/status")
async def get_db_status():
    try:
        from chroma_module.db import get_chroma_collection
        col   = get_chroma_collection()
        count = col.count()
        files = 0
        if count > 0:
            data  = col.get()
            files = len(set(m["filename"] for m in data.get("metadatas", [])))
        return {"status": "online", "segments": count, "audio_files": files}
    except Exception as e:
        return {"status": "offline", "error": str(e), "segments": 0, "audio_files": 0}


# ============================================================
# 🎵 AUDIO LIBRARY
# ============================================================

@app.get("/api/audio/list")
async def list_audio():
    valid = {'.mp3', '.wav', '.aac', '.flac', '.m4a', '.ogg', '.wma'}
    
    # Get seeded files from ChromaDB
    seeded_data = {}
    try:
        from chroma_module.db import get_chroma_collection
        col = get_chroma_collection()
        # ONLY fetch metadatas, do not fetch embeddings or documents! This is 100x faster.
        data = col.get(include=["metadatas"])
        if data and data.get("metadatas"):
            for m in data["metadatas"]:
                if m and "filename" in m:
                    fname = m["filename"]
                    if fname not in seeded_data:
                        seeded_data[fname] = set()
                    # Extract unique scene types / tags
                    if "scene_types" in m and m["scene_types"]:
                        tags = m["scene_types"].split()
                        seeded_data[fname].update(tags)
    except Exception:
        pass
        
    # Get processing state
    try:
        from audio_module import seeder
        processing_file = getattr(seeder, "CURRENT_PROCESSING_FILE", None)
        seeder_status = getattr(seeder, "SEEDER_STATUS_MSG", "Idle")
        is_resting = getattr(seeder, "SEEDER_IS_RESTING", False)
        rest_until = getattr(seeder, "REST_UNTIL", 0)
    except Exception:
        processing_file = None
        seeder_status = "Idle"
        is_resting = False
        rest_until = 0

    files = []
    for f in sorted(DIRS["audio_library"].glob("*.*")):
        if f.suffix.lower() in valid:
            dur = _get_video_duration(str(f))
            dur_str = _seconds_to_timestamp(dur) if dur > 0 else "0:00"
            is_seeded = f.name in seeded_data
            tags = list(seeded_data.get(f.name, []))[:4] # max 4 tags
            
            files.append({
                "name": f.name,
                "size_kb": round(f.stat().st_size / 1024, 1),
                "format": f.suffix.upper().lstrip("."),
                "duration": dur_str,
                "duration_sec": dur,
                "is_seeded": is_seeded,
                "tags": tags if is_seeded else None,
                "is_processing": f.name == processing_file
            })

    import time
    rest_remaining_sec = max(0, int(rest_until - time.time())) if is_resting else 0

    return {
        "files": files, 
        "count": len(files),
        "seeder_status": seeder_status,
        "is_resting": is_resting,
        "rest_remaining_sec": rest_remaining_sec
    }


@app.post("/api/audio/upload")
async def upload_audio(files: List[UploadFile] = File(...)):
    saved = []
    for f in files:
        dest = DIRS["audio_library"] / f.filename
        if not dest.exists():
            dest.write_bytes(await f.read())
            saved.append(f.filename)
    return {"saved": saved, "count": len(saved)}


@app.post("/api/audio/seed")
async def seed_audio(background_tasks: BackgroundTasks):
    if not _get_api_key():
        raise HTTPException(400, "API key not configured")
    def _seed():
        try:
            from audio_module.seeder import seed_audio_library
            seed_audio_library()
        except Exception as e:
            print(f"[SEED] Error: {e}")
    background_tasks.add_task(_seed)
    return {"message": "Seeding started in background"}


@app.get("/api/audio/file/{filename}")
async def get_audio_file(filename: str):
    p = DIRS["audio_library"] / filename
    if not p.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(str(p))

@app.get("/api/audio/seeder-status")
async def get_seeder_status():
    """Return real-time seeder state + daily rate-limit tracker info."""
    try:
        from audio_module import seeder
        processing_file = getattr(seeder, "CURRENT_PROCESSING_FILE", None)
        seeder_status = getattr(seeder, "SEEDER_STATUS_MSG", "Idle")
        is_resting = getattr(seeder, "SEEDER_IS_RESTING", False)
        rest_until = getattr(seeder, "REST_UNTIL", 0)
    except Exception:
        processing_file = None
        seeder_status = "Idle"
        is_resting = False
        rest_until = 0
    
    daily = _get_daily_tracker_status()
    from config import MAX_DAILY_BREAKS
    
    now = time.time()
    rest_remaining_sec = max(0, int(rest_until - now)) if is_resting else 0
    daily_rest_remaining = max(0, int(daily.get("rest_until", 0) - now))
    
    return {
        "processing_file": processing_file,
        "status": seeder_status,
        "is_resting": is_resting,
        "rest_remaining_sec": rest_remaining_sec,
        "daily_breaks_used": daily.get("breaks_used", 0),
        "daily_breaks_max": MAX_DAILY_BREAKS,
        "daily_date": daily.get("date", ""),
        "daily_rest_remaining_sec": daily_rest_remaining,
        "is_24h_break": daily_rest_remaining > 0,
    }


# ============================================================
# 🎬 VIDEO UPLOAD & STREAMING
# ============================================================

@app.post("/api/video/upload")
async def upload_video_endpoint(file: UploadFile = File(...)):
    """Save uploaded video, extract thumbnail & duration."""
    fname     = file.filename or f"video_{int(time.time())}.mp4"
    temp_path = DIRS["temp"] / f"upload_{int(time.time()*1000)}_{fname}"
    temp_path.write_bytes(await file.read())

    dur     = _get_video_duration(str(temp_path))
    dur_str = _seconds_to_timestamp(dur) if dur > 0 else "0:00"

    t_dir     = _thumb_dir(fname)
    t_path    = os.path.join(t_dir, "thumbnail.jpg")
    thumb_b64 = None
    if _extract_frame_thumbnail(str(temp_path), "00:01", t_path):
        thumb_b64 = _encode_b64(t_path)

    w_path    = os.path.join(t_dir, "waveform.png")
    waveform_b64 = None
    if _extract_waveform(str(temp_path), w_path):
        waveform_b64 = _encode_b64(w_path)

    return {
        "name":         fname,
        "path":         str(temp_path),
        "size_mb":      round(temp_path.stat().st_size / 1024 / 1024, 2),
        "duration":     dur_str,
        "duration_sec": dur,
        "thumbnail_b64": thumb_b64,
        "waveform_b64": waveform_b64,
        "is_muted": False,
    }


@app.get("/api/video/stream")
async def stream_video(path: str):
    """Stream a video file to the browser."""
    p = Path(path)
    if not p.exists():
        raise HTTPException(404, "Video file not found")
    return FileResponse(str(p), media_type="video/mp4")


# ============================================================
# 🤖 AI ANALYSIS  (single or batch)
# ============================================================

def _concat_videos(paths: list[str]) -> str:
    out_path = DIRS["temp"] / f"concat_{int(time.time())}.mp4"
    list_file = DIRS["temp"] / f"list_{int(time.time())}.txt"
    lines = [f"file '{str(Path(p).absolute()).replace(chr(92), '/')}'" for p in paths]
    list_file.write_text("\n".join(lines), encoding="utf-8")
    
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(out_path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[FFMPEG] Fast concat failed, re-encoding... {res.stderr}")
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c:v", "libx264", "-c:a", "aac", str(out_path)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed: {res.stderr}")
    return str(out_path)

@app.post("/api/video/analyze")
async def analyze_video_endpoint(data: dict):
    """
    Analyze one (or more) videos with Gemini AI using per-clip queue system.
    Each clip is analyzed separately to prevent timeout on long concatenated videos.
    Body: { "video_paths": ["..."], "mode": "suggest"|"auto" }
    """
    api_key = _get_api_key()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise HTTPException(400, "API key not configured. Open ⚙️ Settings and save your key.")

    video_paths = data.get("video_paths", [])
    if data.get("video_path"):
        video_paths.append(data.get("video_path"))
    mode = data.get("mode", "suggest")

    if not video_paths:
        raise HTTPException(400, "No video files provided")

    for p in video_paths:
        if not os.path.exists(p):
            raise HTTPException(404, f"Video file not found: {p}")

    try:
        from video_module.uploader import upload_video
        from video_module.analyzer import analyze_video
        from video_module.sequencer import extract_clip_sequence

        # ─────────────────────────────────────────────────
        # QUEUE SYSTEM: Analyze each clip SEPARATELY
        # This prevents timeout on long videos and gives
        # better per-clip detail from Gemini
        # ─────────────────────────────────────────────────
        all_clips = []
        clip_index = 1
        
        for vp in video_paths:
            video_dur = _get_video_duration(vp)
            print(f"[ANALYZE] Analyzing clip #{clip_index}: {os.path.basename(vp)} ({video_dur}s)")
            
            # Upload single clip
            try:
                video_file, upload_path = upload_video(vp, compress=True)
            except Exception as e:
                print(f"[ANALYZE] ⚠️ Upload failed for {vp}: {e}")
                # Fallback: upload without compression
                try:
                    video_file, upload_path = upload_video(vp, compress=False)
                except Exception as e2:
                    print(f"[ANALYZE] ❌ Upload completely failed for {vp}: {e2}")
                    continue
            
            # Analyze single clip
            try:
                analysis = analyze_video(video_file)
            except Exception as e:
                print(f"[ANALYZE] ⚠️ Analysis failed for clip #{clip_index}: {e}")
                # Create a fallback clip entry
                analysis = {
                    "total_clips": 1,
                    "clips": [{
                        "id": clip_index,
                        "start": "00:00",
                        "end": _seconds_to_timestamp(min(video_dur, 30)),
                        "description": f"Clip #{clip_index} from {os.path.basename(vp)}",
                        "scene_type": "general",
                        "energy_level": "medium",
                        "mood": "neutral",
                        "best_segment": {"start": "00:00", "end": _seconds_to_timestamp(min(video_dur, 10))},
                        "hook_potential": 5,
                        "flag_priority": 2,
                    }],
                    "current_sequence_score": 5,
                    "sequence_issues": ["Analysis error — manual review recommended"],
                    "recommended_order": [clip_index],
                    "recommended_order_reasoning": "Only one clip analyzed successfully."
                }
            
            # Adjust clip IDs to be globally unique
            for clip in analysis.get("clips", []):
                clip["id"] = clip_index
                clip["video_path"] = vp
                clip["video_name"] = os.path.basename(vp)
                clip_index += 1
            
            all_clips.append(analysis)
        
        # ─────────────────────────────────────────────────
        # MERGE: Combine all per-clip analyses into one
        # ─────────────────────────────────────────────────
        merged_clips = []
        total_score = 0
        all_issues = []
        combined_recommended = []
        all_reasonings = []
        
        for idx, ana in enumerate(all_clips):
            for clip in ana.get("clips", []):
                merged_clips.append(clip)
            total_score += ana.get("current_sequence_score", 5)
            all_issues.extend(ana.get("sequence_issues", []))
            combined_recommended.extend(ana.get("recommended_order", []))
            reason = ana.get("recommended_order_reasoning", "")
            if reason:
                all_reasonings.append(f"Clip batch #{idx+1}: {reason}")
        
        avg_score = round(total_score / max(len(all_clips), 1), 1)
        
        combined_analysis = {
            "total_clips": len(merged_clips),
            "clips": merged_clips,
            "current_sequence_score": avg_score,
            "sequence_issues": all_issues,
            "recommended_order": list(range(1, len(merged_clips) + 1)),
            "recommended_order_reasoning": "; ".join(all_reasonings) if all_reasonings else "Sequential order from timeline."
        }
        
        from video_module.sequencer import extract_clip_sequence
        sequenced = extract_clip_sequence(combined_analysis)
        
        # ─────────────────────────────────────────────────
        # AUDIO MATCHING
        # ─────────────────────────────────────────────────
        audio_results = {}
        try:
            from audio_module.searcher import search_audio_for_scene
            from chroma_module.db import get_chroma_collection
            col = get_chroma_collection()
            if col.count() > 0:
                for clip in sequenced:
                    hits = search_audio_for_scene(
                        clip_description=clip.get("description", ""),
                        mood=clip.get("mood", ""),
                        scene_type=clip.get("scene_type", ""),
                        n_results=2,
                    )
                    if hits:
                        audio_results[str(clip["id"])] = hits
        except Exception as e:
            print(f"[ANALYZE] Audio search skipped: {e}")
        
        # ─────────────────────────────────────────────────
        # AUTO-ASSEMBLE
        # ─────────────────────────────────────────────────
        final_path = None
        if mode == "auto":
            try:
                from video_module.assembler import assemble_video
                # For auto mode, concatenate all clips first
                concat_path = _concat_videos(video_paths)
                final_path = assemble_video(concat_path, sequenced)
            except Exception as e:
                print(f"[ANALYZE] Assembly skipped: {e}")
                import traceback
                traceback.print_exc()
        
        return {
            "success":      True,
            "analysis":     combined_analysis,
            "sequenced":    sequenced,
            "audio_results":audio_results,
            "final_video":  final_path,
            "total_clips":  len(merged_clips),
            "score":        avg_score,
        }

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        raise HTTPException(500, f"Analysis failed: {e}\n{traceback.format_exc()}")


# ============================================================
# 💬 CHAT  — three modes: general + script + script-creator
# ============================================================


def _build_image_prompts(scenes_text: str) -> list[dict]:
    """
    Script ke scenes se image generation prompts banao.
    Max 5 scenes per image. Agar 5+ scenes hain to multiple prompts.
    Returns: [{"prompt_number":1, "prompt":"...", "copy_text":"..."}, ...]
    """
    # Scenes ko parse karo — har scene Scene X se start hota hai
    import re
    scenes = re.split(r'(?=Scene\s*\d+)', scenes_text)
    # Filter empty scenes
    scenes = [s.strip() for s in scenes if s.strip() and 'Scene' in s[:10]]
    if not scenes:
        # Fallback: poori script ko ek hi prompt banao
        return [{
            "prompt_number": 1,
            "prompt": _make_single_prompt(scenes_text, 1, 1),
            "copy_text": _make_single_prompt(scenes_text, 1, 1),
        }]

    prompts = []
    CHUNK = 5  # 5 scenes per image
    for i in range(0, len(scenes), CHUNK):
        chunk = scenes[i:i+CHUNK]
        prompt_num = (i // CHUNK) + 1
        total_prompts = (len(scenes) + CHUNK - 1) // CHUNK
        prompt_text = _make_storyboard_prompt(chunk, prompt_num, total_prompts, len(scenes))
        prompts.append({
            "prompt_number": prompt_num,
            "total_prompts": total_prompts,
            "scenes_in_this": f"Scenes {i+1}-{min(i+CHUNK, len(scenes))}",
            "prompt": prompt_text,
            "copy_text": prompt_text,
        })
    return prompts


def _make_storyboard_prompt(scenes: list, prompt_num: int, total: int, total_scenes: int) -> str:
    """Ek cinematic storyboard grid prompt banao for given scenes."""
    scene_descriptions = []
    for s in scenes:
        # Extract scene info
        lines = s.strip().split('\n')
        header = lines[0].strip() if lines else 'Scene'
        # Collect action + dialogue
        action_lines = []
        for line in lines[1:]:
            if 'Shot:' in line or 'Action:' in line or 'Dialogue' in line:
                action_lines.append(line.strip())
        desc = ' | '.join(action_lines[:2]) if action_lines else header
        scene_descriptions.append(f"{header}: {desc[:200]}")

    scenes_joined = '\n'.join(scene_descriptions)
    part_label = f"Part {prompt_num}/{total}" if total > 1 else ""

    return f"""Create a high-quality, cinematic multi-row storyboard grid for a short film {part_label}.

Structure: Each row represents one scene with 3-4 cinematic frames (close-up, medium shot, wide shot). Left side has scene title and description in Hindi/English.

Visual Style: Professional film aesthetic, moody cinematic lighting, highly detailed, realistic Indian middle-class setting, consistent character appearance across all frames. Dark background like a film editor timeline.

Scenes to depict:
{scenes_joined}

Format: Dark background storyboard grid with scene descriptions on left, 3-4 film stills per row showing action progression. All frames consistent in tone and lighting."""


def _make_single_prompt(text: str, num: int, total: int) -> str:
    """Fallback: single prompt for non-scene text."""
    return f"""Create a high-quality, cinematic storyboard grid for a short film.

Visual Style: Professional film aesthetic, moody lighting, highly detailed, realistic characters, consistent appearance.

Script:
{text[:2000]}

Generate 4-5 rows of cinematic film stills showing the key moments."""


@app.get("/api/chat/script-creator/stream")
async def chat_script_creator_stream(
    message: str = Query(...),
    stage: str = Query("idea"),
    user_info: str = Query(""),
):
    """
    SSE Streaming endpoint for Script Creator mode.
    stage="idea" → AI clarifying questions puchhega (gender, solo, team, setup area)
    stage="generate" → Full script + image prompts stream karega
    
    Returns text/event-stream with events:
      - token: streaming text chunk
      - image_prompts: JSON array of image generation prompts
      - done: streaming complete
      - error: error message
    """
    api_key = _get_api_key()
    if not api_key or api_key == "your_gemini_api_key_here":
        async def err_gen():
            yield f"data: {json.dumps({'type': 'error', 'message': 'API key not configured. Open Settings to configure.'})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return StreamingResponse(err_gen(), media_type="text/event-stream")

    async def event_stream():
        try:
            from google import genai as _genai
            client = _genai.Client(api_key=api_key)
            model = _get_model()

            if stage == "idea":
                # ── Clarifying Questions Stage ──
                system_prompt = """You are an award-winning short film director and screenwriter. A user wants you to create a cinematic short film script.

Your FIRST job: BEFORE writing any script, ask the user these clarifying questions in a friendly, conversational way (Hindi/Hinglish):

1. Gender: aap male ho ya female?
2. Solo Creator? Kitne log team mein hain? Kitne ladke, kitni ladkiyan?
3. Setup Area: Kahan shoot kar sakte ho — sirf room, streets bhi, ya full city?

Just ask these questions naturally. DO NOT write the script yet. Be encouraging! Keep it 3-5 lines max."""

                full_prompt = f"{system_prompt}\n\nUser's idea: {message}"

            else:
                # ── Full Script Generation Stage ──
                parts = []
                if user_info:
                    parts.append(f"User Info: {user_info}")
                parts.append(f"User's idea/script: {message}")
                context_str = "\n".join(parts)

                system_prompt = f"""You are an award-winning short film director and screenwriter, trained in Indian storytelling (Sacred Games, Kota Factory, Gully Boy). Your job: take the user's idea and turn it into a COMPLETE, shoot-ready cinematic short script.

CRITICAL RULES:
1. Write in natural Hindi/Hinglish — real people's language, not textbook Hindi.
2. Hook in first 3-5 seconds.
3. One central emotional truth — something relatable.
4. Twist or emotional punch at the end.
5. Solo-shoot friendly — mirror scenes, voiceover, object cutaways instead of second actor.
6. Default to single-actor scenarios based on user info.
7. Total runtime: 60-120 seconds.

OUTPUT FORMAT (follow EXACTLY):
1. Title + Logline
2. Hook Line / Opening Shot
3. Scene-by-Scene Breakdown (each scene: Shot type, Action, Dialogue, Performance note, Duration in seconds)
4. Solo-Shoot Adaptation Notes
5. Minimal Prop/Location List
6. Background Music/Sound Mood
7. On-Screen Text/Caption Suggestions
8. Total Runtime Target

After the script, add a section:

===IMAGE GENERATION SCENES===
(Extract EXACTLY the visual description of each scene for image generation — one line per scene, numbered Scene 1, Scene 2, etc. Write in English for the image AI. Keep each scene description 1-2 sentences describing the visual action, shot type, lighting, and emotion.)

Write the FULL script now. Do NOT ask more questions. Infer missing details intelligently.

{context_str}"""

                full_prompt = system_prompt

            # ── Stream the response ──
            response = client.models.generate_content_stream(
                model=model,
                contents=[{"role": "user", "parts": [{"text": full_prompt}]}],
            )

            full_text = ""
            for chunk in response:
                token = chunk.text if hasattr(chunk, 'text') else str(chunk)
                if token:
                    full_text += token
                    yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"

            # ── If in generate mode, also parse and send image prompts ──
            if stage == "generate":
                # Extract scenes section for image prompts
                import re
                img_section = ""
                img_match = re.search(r'===IMAGE GENERATION SCENES===\s*\n(.*?)(?:\n===|\Z)', full_text, re.DOTALL)
                if img_match:
                    img_section = img_match.group(1).strip()
                else:
                    # Fallback: use the scene-by-scene section
                    scene_match = re.search(r'(Scene\s*\d+.*?)(?:Solo-Shoot|Minimal Prop|Background Music|===|\Z)', full_text, re.DOTALL | re.IGNORECASE)
                    if scene_match:
                        img_section = scene_match.group(1).strip()

                img_prompts = _build_image_prompts(img_section if img_section else full_text)
                yield f"data: {json.dumps({'type': 'image_prompts', 'prompts': img_prompts})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    })

@app.post("/api/chat/general")
async def chat_general(data: dict):
    """
    General mode: casual conversation — uses Gemini directly if key set,
    else falls back to local rule-based replies.
    NOT saved. AI does NOT act on this.
    """
    message = data.get("message", "").strip()
    context = data.get("context", {})

    api_key = _get_api_key()
    if api_key and api_key != "your_gemini_api_key_here":
        try:
            from google import genai as _genai
            client = _genai.Client(api_key=api_key)
            model  = _get_model()

            system_prompt = (
                "You are HyperEdit AI, a friendly video editing assistant. "
                "Answer casually about video editing, audio, effects, storytelling, and creativity. "
                "Keep replies concise (2-4 sentences). Do NOT execute or promise any edits."
            )
            if context.get("video_name"):
                system_prompt += f" The user has loaded a video called '{context['video_name']}'."

            resp = client.models.generate_content(
                model=model,
                contents=[{"role": "user", "parts": [{"text": f"{system_prompt}\n\nUser: {message}"}]}],
            )
            reply = resp.text.strip()
            return {"reply": reply, "action": None}
        except Exception as e:
            print(f"[CHAT-GENERAL] Gemini error: {e}")

    # Fallback rule-based
    msg = message.lower()
    if any(w in msg for w in ["transition", "cut", "jump", "fade"]):
        return {"reply": "Jump cuts work best for high-energy content, while fades add a cinematic feel. Try matching your cuts to the beat of your music!", "action": None}
    if any(w in msg for w in ["color", "grade", "lut"]):
        return {"reply": "Color grading can completely transform the mood. A teal-orange LUT is popular for cinematic looks, while desaturation adds drama.", "action": None}
    if any(w in msg for w in ["audio", "music", "sound"]):
        return {"reply": "Good audio makes or breaks a video. Layer ambient sound under your main audio for depth, and duck music under dialogue.", "action": None}
    return {"reply": "Great question! Video editing is all about rhythm, pacing, and emotion. What specific aspect would you like to explore?", "action": None}


@app.post("/api/chat/script")
async def chat_script(data: dict):
    """
    Script mode: AI reads the editing script and returns structured edit commands
    that the frontend can actually apply to the timeline / trigger analysis.
    """
    message   = data.get("message", "").strip()
    context   = data.get("context", {})
    clips     = context.get("clips", [])
    video_path= context.get("video_path", "")

    api_key = _get_api_key()
    if not api_key or api_key == "your_gemini_api_key_here":
        return {
            "reply":   "⚠️ API key not set. Open ⚙️ Settings to configure your Gemini key.",
            "action":  None,
            "commands": [],
        }

    try:
        from google import genai as _genai
        client = _genai.Client(api_key=api_key)
        model  = _get_model()

        clips_info = json.dumps(clips[:10], indent=2) if clips else "No clips analysed yet."

        system_prompt = f"""You are HyperEdit AI Script Engine.
The user gives you editing instructions. You MUST respond in this exact JSON format (no markdown):
{{
  "reply": "Human-readable explanation of what you will do",
  "commands": [
    {{"type": "analyze", "reason": "why"}},
    {{"type": "seek", "seconds": 42}},
    {{"type": "trim", "clip_id": 1, "new_start": "00:05", "new_end": "00:15"}},
    {{"type": "reorder", "clip_ids": [3,1,2]}},
    {{"type": "message", "text": "some info to show user"}}
  ]
}}
Available command types: analyze, seek, trim, reorder, message.
Current clips: {clips_info}
If user asks to analyse, always include {{"type":"analyze"}}.
If no command matches, use message type only."""

        resp = client.models.generate_content(
            model=model,
            contents=[{"role": "user", "parts": [{"text": f"{system_prompt}\n\nUser instruction: {message}"}]}],
        )
        raw = resp.text.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        parsed = json.loads(raw)
        return {
            "reply":    parsed.get("reply", "Done."),
            "action":   None,
            "commands": parsed.get("commands", []),
        }

    except json.JSONDecodeError:
        # Gemini replied but not JSON — treat as plain reply
        try:
            return {"reply": resp.text[:400], "action": None, "commands": []}
        except Exception:
            pass
        return {"reply": "AI replied but could not parse commands. Try rephrasing.", "action": None, "commands": []}
    except Exception as e:
        import traceback
        print(f"[CHAT-SCRIPT] Error: {traceback.format_exc()}")
        return {
            "reply":    f"Script engine error: {str(e)}",
            "action":   None,
            "commands": [],
        }


# ============================================================
# 🗑️ CLEANUP
# ============================================================

@app.delete("/api/video/cleanup")
async def cleanup_temp():
    count = 0
    for f in DIRS["temp"].glob("upload_*"):
        try:
            f.unlink(); count += 1
        except Exception:
            pass
    return {"deleted": count}


# ============================================================
# 🔴 PORT KILLER
# ============================================================

def _kill_port(port: int):
    try:
        if sys.platform == "win32":
            r = subprocess.run(
                f'netstat -ano | findstr :{port}',
                shell=True, capture_output=True, text=True
            )
            seen = set()
            for line in r.stdout.strip().splitlines():
                parts = line.split()
                if parts and parts[-1].isdigit():
                    pid = int(parts[-1])
                    if pid not in seen:
                        seen.add(pid)
                        subprocess.run(f'taskkill /PID {pid} /F',
                                       shell=True, capture_output=True)
                        print(f"🔴 Killed PID {pid} (port {port})")
        else:
            r = subprocess.run(f'lsof -ti:{port}', shell=True,
                               capture_output=True, text=True)
            for pid in r.stdout.strip().splitlines():
                os.kill(int(pid), 9)
    except Exception as e:
        print(f"Port {port} cleanup: {e}")


def _open_browser(url: str, delay: float = 1.8):
    import threading, webbrowser
    def _go():
        time.sleep(delay)
        webbrowser.open(url)
    threading.Thread(target=_go, daemon=True).start()


# ============================================================
# 🚀 BOOT
# ============================================================
if __name__ == "__main__":
    import uvicorn

    PORT = 8000
    URL  = f"http://localhost:{PORT}"

    for p in [8000, 8001, 8501, 8502, 8503, 8504]:
        _kill_port(p)
    time.sleep(0.6)

    # Re-read env after killing old processes
    _reload_env()
    key   = os.environ.get("GEMINI_API_KEY", "").strip()
    model = _get_model()

    print("=" * 52)
    print("   🎬  HyperEdit AI  —  FastAPI Backend  v2.1")
    print("=" * 52)
    print(f"✅  API Key : {key[:8]}...{key[-4:]}" if key and key != "your_gemini_api_key_here"
          else "⚠️  API key NOT set — configure in Settings")
    print(f"🤖  Model  : {model}")
    print(f"🌐  App    : {URL}")
    print(f"📖  Docs   : {URL}/docs")
    print("=" * 52)

    _open_browser(URL, delay=1.8)

    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=PORT,
        reload=True,
        reload_excludes=["temp/*", "output/*", "chroma_store/*", "temp_compressed/*"],
    )
