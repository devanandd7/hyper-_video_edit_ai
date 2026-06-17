"""
Assembler — FFmpeg se final video banana
- DO-PASS approach (Rule 5: subprocess list use karo, string nahi):
    Pass 1: Har clip ko best_segment timestamps se cut karo → temp/ mein save
    Pass 2: Cut clips ko recommended order mein concat karo
- Audio preserve karo
- temp/ folder ko end mein clean karo
"""

import os
import subprocess
import time
from config import OUTPUT_PATH, TEMP_PATH


def _ensure_dir(path: str):
    """Directory exist kare ensure karo."""
    os.makedirs(path, exist_ok=True)


def _timestamp_to_seconds(ts: str) -> str:
    """
    MM:SS ya HH:MM:SS timestamp ko FFmpeg-compatible format mein convert karo.
    FFmpeg HH:MM:SS.xxx format accept karta hai.
    """
    parts = ts.strip().split(":")
    if len(parts) == 2:
        return f"00:{parts[0]}:{parts[1]}"
    elif len(parts) == 3:
        return ts
    return ts


def cut_clip(input_video: str, clip: dict, clip_index: int) -> str:
    """
    Ek clip ko uske best_segment timestamps se cut karo.
    Returns: path to the cut clip file
    """
    start = _timestamp_to_seconds(clip["use_start"])
    end = _timestamp_to_seconds(clip["use_end"])
    output_file = os.path.join(TEMP_PATH, f"clip_{clip_index:03d}.mp4")

    print(f"[ASSEMBLER] Cutting clip #{clip['id']}: {start} → {end} → {output_file}")

    # Rule 5: subprocess list use karo, string nahi
    cmd = [
        "ffmpeg",
        "-y",                    # Overwrite without asking
        "-i", input_video,       # Input file first for accurate seeking
        "-ss", start,            # Start timestamp
        "-to", end,              # End timestamp
        "-c:v", "libx264",     # Re-encode video
        "-c:a", "aac",         # Re-encode audio
        "-preset", "ultrafast",# Fastest encoding for clip extraction
        output_file,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[ASSEMBLER] ⚠️ FFmpeg cut error: {result.stderr[-300:]}")
        raise RuntimeError(f"FFmpeg failed to cut clip #{clip['id']}")

    if os.path.exists(output_file):
        size_kb = os.path.getsize(output_file) / 1024
        print(f"[ASSEMBLER]   ✅ Cut complete: {size_kb:.1f} KB")
    else:
        raise RuntimeError(f"[ASSEMBLER] ❌ Output file not created: {output_file}")

    return output_file


def _timestamp_to_float(ts: str) -> float:
    """Convert HH:MM:SS or MM:SS to seconds as float."""
    parts = [float(p) for p in ts.strip().split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return float(parts[0])


def _best_segment_times(clip: dict) -> tuple[str, str]:
    """Return start/end MM:SS/HH:MM:SS for the clip best_segment or use_start/use_end."""
    if clip.get("use_start") and clip.get("use_end"):
        return clip["use_start"], clip["use_end"]

    best = clip.get("best_segment") or {}
    if isinstance(best, dict) and best.get("start") and best.get("end"):
        return best["start"], best["end"]

    if clip.get("start") and clip.get("end"):
        return clip["start"], clip["end"]

    raise ValueError(f"[ASSEMBLER] No valid start/end timestamps for clip {clip.get('id')}")


def create_best_segment_preview(input_video: str, clip: dict, output_file: str | None = None) -> str:
    """Extract the clip best segment and add a visible BEST PART label."""
    start, end = _best_segment_times(clip)
    duration = _timestamp_to_float(end) - _timestamp_to_float(start)
    if duration <= 0:
        raise ValueError(f"[ASSEMBLER] Invalid best segment duration: {start} to {end}")

    _ensure_dir(OUTPUT_PATH)
    if output_file is None:
        base = Path(input_video).stem
        output_file = os.path.join(OUTPUT_PATH, f"{base}_best_preview.mp4")

    vf = (
        f"drawtext=text='BEST PART':fontcolor=white:fontsize=36:box=1:boxcolor=black@0.7:"
        f"x=(w-text_w)/2:y=h-90:enable='between(t,{_timestamp_to_float(start)},{_timestamp_to_float(end)})'"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-ss", start,
        "-i", input_video,
        "-t", str(duration),
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-b:a", "64k",
        output_file,
    ]

    print(f"[ASSEMBLER] Creating preview clip: {start} → {end} → {output_file}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[ASSEMBLER] ⚠️ Preview creation failed: {result.stderr[-300:]}")
        raise RuntimeError("FFmpeg failed to create preview clip")

    return output_file


def mark_best_segment_on_video(input_video: str, clip: dict, output_file: str | None = None) -> str:
    """Mark start/end flags and a visible BEST PART overlay on the full video."""
    start, end = _best_segment_times(clip)
    start_sec = _timestamp_to_float(start)
    end_sec = _timestamp_to_float(end)
    if end_sec <= start_sec:
        raise ValueError(f"[ASSEMBLER] Invalid best segment duration: {start} to {end}")

    _ensure_dir(OUTPUT_PATH)
    if output_file is None:
        base = Path(input_video).stem
        output_file = os.path.join(OUTPUT_PATH, f"{base}_marked_full.mp4")

    vf = (
        f"drawtext=text='BEST PART':fontcolor=white:fontsize=36:box=1:boxcolor=black@0.7:"
        f"x=(w-text_w)/2:y=h-90:enable='between(t,{start_sec},{end_sec})',"
        f"drawtext=text='START':fontcolor=white:fontsize=28:box=1:boxcolor=green@0.8:"
        f"x=10:y=10:enable='between(t,{start_sec},{start_sec+0.8})',"
        f"drawtext=text='END':fontcolor=white:fontsize=28:box=1:boxcolor=red@0.8:"
        f"x=10:y=50:enable='between(t,{end_sec},{end_sec+0.8})'"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-i", input_video,
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "fast",
        "-c:a", "copy",
        output_file,
    ]

    print(f"[ASSEMBLER] Marking full video best segment: {start} → {end} → {output_file}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[ASSEMBLER] ⚠️ Marked full video creation failed: {result.stderr[-300:]}")
        raise RuntimeError("FFmpeg failed to mark best segment on full video")

    return output_file


def concat_clips(clip_files: list[str]) -> str:
    """
    Sabhi cut clips ko ek final video mein join karo (concat demuxer).
    Returns: final video path
    """
    timestamp = int(time.time())
    output_file = os.path.join(OUTPUT_PATH, f"final_{timestamp}.mp4")
    _ensure_dir(OUTPUT_PATH)

    # Step 1: Create concat file list
    concat_list_path = os.path.join(TEMP_PATH, "concat_list.txt")
    with open(concat_list_path, "w") as f:
        for clip_path in clip_files:
            # FFmpeg concat demuxer needs absolute or properly escaped paths
            abs_path = os.path.abspath(clip_path).replace("\\", "/")
            f.write(f"file '{abs_path}'\n")

    print(f"[ASSEMBLER] Concatenating {len(clip_files)} clips → {output_file}")

    # Step 2: Run concat
    cmd = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_list_path,
        "-c:v", "libx264",
        "-c:a", "aac",
        "-preset", "fast",
        output_file,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[ASSEMBLER] ⚠️ FFmpeg concat error: {result.stderr[-300:]}")
        raise RuntimeError("FFmpeg concat failed")

    # Clean up concat list
    if os.path.exists(concat_list_path):
        os.remove(concat_list_path)

    size_mb = os.path.getsize(output_file) / (1024 * 1024)
    print(f"[ASSEMBLER] ✅ Final video created: {size_mb:.1f} MB")
    return output_file


def assemble_video(input_video: str, sequenced_clips: list[dict]) -> str:
    """
    Main assembler function.
    1. Cut each clip (Pass 1)
    2. Concat all cuts (Pass 2)
    3. Clean temp/ folder
    Returns: path to final video
    """
    print(f"[ASSEMBLER] 🎬 Starting assembly for: {input_video}")
    _ensure_dir(TEMP_PATH)

    # Pass 1: Cut all clips
    cut_files = []
    for i, clip in enumerate(sequenced_clips):
        cut_file = cut_clip(input_video, clip, i + 1)
        cut_files.append(cut_file)

    # Pass 2: Concat into final video
    final_video = concat_clips(cut_files)

    # Clean temp folder
    clean_temp()

    return final_video


def clean_temp():
    """temp/ folder ke saare files delete karo."""
    import shutil
    if os.path.exists(TEMP_PATH):
        shutil.rmtree(TEMP_PATH)
        os.makedirs(TEMP_PATH, exist_ok=True)
        print("[ASSEMBLER] 🧹 Temp folder cleaned")
