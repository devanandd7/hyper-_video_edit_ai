"""
Video Analyzer — Gemini se clip-by-clip analysis lena
- Model .env se uthao, response_mime_type="application/json"
- Prompt EXACT blueprint ke according
- Invalid JSON aaye to MAX_RETRY baar retry karo (Rule 8)
- Schema 1 ke against validate karo
"""

import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from google import genai
from config import MAX_RETRY, VIDEO_ANALYSIS_TIMEOUT

# ============================================================
# 📝 EXACT Prompt — Blueprint se copy kiya gaya
# ============================================================
ANALYSIS_PROMPT = """You are a world-class cinematographer AND choreographer AI.

You are analyzing raw footage for a professional short-form video edit. Watch this video like a director of photography — study every frame for its cinematic value.

## YOUR TASK:
1. Detect every scene/angle change — create a numbered list of clips (starting at 1).
2. For EACH clip, provide a DEEP CINEMATIC ANALYSIS:

   ### Required fields per clip:
   - id: <number> — unique clip number
   - start, end: timestamps in MM:SS format
   - shot_type: one of ["wide", "medium", "close-up", "extreme-close-up", "over-the-shoulder", "aerial", "low-angle", "high-angle", "tracking", "dolly", "panning", "static", "handheld", "POV", "establishing"]
   - camera_angle: describe camera angle in detail (e.g. "low angle looking up at subject, emphasizing power", "eye-level tracking shot")
   - emotion: dominant emotion visible in the clip (e.g. "joy", "tension", "sadness", "surprise", "awe", "nostalgia", "excitement")
   - view: perspective style ("first-person POV", "third-person observer", "omniscient top-down", "intimate close")
   - background: describe the background/setting in detail (e.g. "sunset beach, golden hour, waves crashing", "dark indoor room with moody lighting and shadows", "busy city street at night with neon signs")
   - focus: what is in focus / depth-of-field analysis (e.g. "shallow depth of field — subject sharp, background blurred", "deep focus — everything sharp", "soft focus with motion blur", "sharp focus on hands/object")
   - composition: describe the visual composition (e.g. "rule of thirds — subject on left third", "symmetrical center framing", "leading lines into subject", "frame-within-frame")
   - lighting: lighting analysis (e.g. "golden hour natural backlight", "harsh top-down shadow", "soft diffused overhead", "neon practical lights", "silhouette")
   - color_palette: colors dominating the frame (e.g. "teal-orange cinematic", "desaturated cool blues", "warm amber + skin tones", "high-contrast monochrome")
   - energy_level: one of ["very-low", "low", "medium", "high", "peak"]
   - scene_type: one of ["establishing", "action", "dialogue", "reaction", "transition", "climax", "resolution", "montage"]
   - mood: single word for overall emotional tone
   - hook_potential: 1-10 rating — how likely this clip grabs viewer attention
   - flag_priority: number — 1 = MUST USE as hero clip, 2 = good supporting clip, 3 = optional/drop
   - best_segment: the single BEST 4-8 second portion of this clip — exact { "start": "MM:SS", "end": "MM:SS" }
   - description: write a 2-3 sentence cinematic description like a director's notes — cover: what is happening, the emotional beat, the visual strength, why it works
   - sound_design: suggest background sound / SFX / music that fits this clip (e.g. "cinematic riser + deep bass hit", "soft piano with wind ambience", "crowd chatter + footsteps")
   - transition_suggestion: how to best transition from previous clip to this one (e.g. "hard cut on beat", "crossfade 0.5s", "dip to black", "match cut on motion")

3. OVERALL VIDEO RATING:
   - current_sequence_score: 1-10 rating for the ORIGINAL clip order
   - sequence_issues: list specific issues (mention clip IDs)

4. RECOMMENDED SEQUENCE:
   - recommended_order: array of clip IDs in the BEST playback order for maximum emotional impact and viewer retention
   - recommended_order_reasoning: 3-4 sentences explaining WHY this order works (emotional arc, pacing, hook structure)

IMPORTANT: Return ONLY valid JSON. No markdown, no explanation outside JSON.

{
  "total_clips": <number>,
  "clips": [
    {
      "id": 1,
      "start": "00:00",
      "end": "00:05",
      "shot_type": "close-up",
      "camera_angle": "eye-level close-up, subject looking directly into lens",
      "emotion": "excitement",
      "view": "intimate close",
      "background": "sunlit room with bookcase, warm ambient",
      "focus": "shallow depth of field — subject's face sharp, background soft",
      "composition": "rule of thirds — subject on left, negative space on right",
      "lighting": "soft window light from camera left, gentle shadow on right",
      "color_palette": "warm amber + cream tones",
      "energy_level": "medium",
      "scene_type": "reaction",
      "mood": "curious",
      "hook_potential": 8,
      "flag_priority": 1,
      "best_segment": { "start": "00:01", "end": "00:04" },
      "description": "A tight close-up of the subject's face as they discover something unexpected. The eyes widen with genuine surprise, drawing the viewer into the moment. The warm window light creates a soft, inviting glow that makes this feel intimate and real.",
      "sound_design": "soft piano arpeggio + breath intake",
      "transition_suggestion": "hard cut on beat"
    }
  ],
  "current_sequence_score": 7,
  "sequence_issues": ["Clip #3 is too slow after the high-energy Clip #2", "Clip #1 and #5 have similar composition, causing visual fatigue"],
  "recommended_order": [2, 1, 3, 5, 4],
  "recommended_order_reasoning": "Starting with Clip #2 hooks viewers immediately with high energy. Clip #1 provides emotional context and intimacy. The pacing then builds through #3 to #5's climactic peak, ending with #4's resolution for a satisfying emotional arc."
}
"""


def _extract_json_object(text: str) -> str:
    start = text.find("{")
    if start == -1:
        raise ValueError("No JSON object found in response")

    depth = 0
    in_string = False
    escape = False
    for idx, ch in enumerate(text[start:], start):
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:idx + 1]

    raise ValueError("Unclosed JSON object in response")


def _parse_time_segment(segment: str) -> tuple[str, str] | None:
    if not isinstance(segment, str):
        return None
    match = re.search(r"(\d{1,2}:\d{2})\s*[-–—]\s*(\d{1,2}:\d{2})", segment)
    if match:
        return match.group(1), match.group(2)
    match = re.search(r"(\d{1,2}:\d{2})\s*(to|until|–|—)\s*(\d{1,2}:\d{2})", segment, re.IGNORECASE)
    if match:
        return match.group(1), match.group(3)
    return None


def _normalize_clip_fields(clip: dict) -> dict:
    if not isinstance(clip, dict):
        return clip

    if "best_segment" in clip and isinstance(clip["best_segment"], str):
        parsed = _parse_time_segment(clip["best_segment"])
        if parsed:
            clip["best_segment"] = {"start": parsed[0], "end": parsed[1]}

    if "best_segment" in clip and isinstance(clip["best_segment"], dict):
        best = clip["best_segment"]
        if best.get("start") and not best.get("end") and best.get("end_time"):
            best["end"] = best["end_time"]
        if best.get("end") and not best.get("start") and best.get("start_time"):
            best["start"] = best["start_time"]
        if best.get("start") and best.get("end"):
            clip["best_segment"] = {"start": best["start"], "end": best["end"]}

    if "start" not in clip and isinstance(clip.get("best_segment"), dict):
        clip["start"] = clip["best_segment"].get("start")
    if "end" not in clip and isinstance(clip.get("best_segment"), dict):
        clip["end"] = clip["best_segment"].get("end")

    if "best_segment" not in clip and clip.get("start") and clip.get("end"):
        clip["best_segment"] = {"start": clip["start"], "end": clip["end"]}

    return clip


def get_client():
    """Shared Gemini client. API key config se leta hai."""
    from config import GEMINI_API_KEY, GEMINI_MODEL
    api_key = GEMINI_API_KEY
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "❌ GEMINI_API_KEY not set! Add real key to .env or sidebar."
        )
    return genai.Client(api_key=api_key)


def _validate_analysis_json(data: dict) -> bool:
    """
    Schema ke against analysis JSON validate karo.
    Required fields: total_clips, clips, description, start, end, best_segment
    New cinematic fields (shot_type, camera_angle, etc.) are optional — accepted but not required.
    Returns True if valid, False otherwise.
    """
    required_top = ["total_clips", "clips", "current_sequence_score",
                    "sequence_issues", "recommended_order", "recommended_order_reasoning"]
    for key in required_top:
        if key not in data:
            print(f"[ANALYZER] ❌ Missing top-level key: {key}")
            return False

    if not isinstance(data["clips"], list):
        print("[ANALYZER] ❌ 'clips' must be a list")
        return False

    if len(data["clips"]) != data["total_clips"]:
        print(f"[ANALYZER] ❌ total_clips ({data['total_clips']}) != len(clips) ({len(data['clips'])})")
        return False

    for clip in data["clips"]:
        required_clip = ["id", "start", "end", "description", "best_segment"]
        for key in required_clip:
            if key not in clip:
                print(f"[ANALYZER] ❌ Clip missing key: {key}")
                return False

        # start and end must be valid-ish timestamps
        for ts_key in ["start", "end"]:
            if not isinstance(clip.get(ts_key), str) or ":" not in clip[ts_key]:
                print(f"[ANALYZER] ❌ Clip {clip.get('id', '?')} {ts_key} invalid: {clip.get(ts_key)}")
                return False

        # best_segment must have start and end
        best = clip.get("best_segment", {})
        if not isinstance(best, dict) or not best.get("start") or not best.get("end"):
            print(f"[ANALYZER] ❌ Clip {clip.get('id', '?')} best_segment missing start/end, using full clip as fallback")
            clip["best_segment"] = {"start": clip["start"], "end": clip["end"]}

        # Optional cinematic fields — just log if missing, don't fail
        optional_fields = ["scene_type", "energy_level", "mood", "shot_type", "camera_angle",
                          "emotion", "view", "background", "focus", "composition", "lighting",
                          "color_palette", "hook_potential", "flag_priority", "sound_design",
                          "transition_suggestion"]
        missing_opt = [f for f in optional_fields if f not in clip]
        if missing_opt:
            print(f"[ANALYZER] ⚠️ Clip {clip.get('id', '?')} missing optional fields: {missing_opt}")

    # recommended_order should contain all clip IDs
    clip_ids = {clip["id"] for clip in data["clips"]}
    recommended_ids = set(data.get("recommended_order", []))
    if clip_ids != recommended_ids:
        print(f"[ANALYZER] ❌ recommended_order IDs don't match clip IDs")

    return True


def analyze_video(video_file) -> dict:
    """
    Uploaded video ko Gemini se analyze karo.
    video_file: uploader.py se return hua file object (has .name and .uri)
    Returns: Schema 1 ke according analysis dict
    """
    print("[ANALYZER] Starting video analysis...")
    client = get_client()

    for attempt in range(1, MAX_RETRY + 1):
        print(f"[ANALYZER] Attempt {attempt}/{MAX_RETRY}...")

        try:
            # Model sirf .env/config se uthao — koi hardcoded default nahi
            from config import GEMINI_MODEL
            model_name = GEMINI_MODEL

            def _do_analysis():
                return client.models.generate_content(
                    model=model_name,
                    contents=[ANALYSIS_PROMPT, video_file],
                    config={
                        "response_mime_type": "application/json",
                    },
                )

            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(_do_analysis)
                response = future.result(timeout=VIDEO_ANALYSIS_TIMEOUT)

            raw_text = response.text
            print(f"[ANALYZER] Gemini response length: {len(raw_text)} chars")

            # Extract JSON object from possible extra text
            json_text = _extract_json_object(raw_text)
            data = json.loads(json_text)

            # Normalize clip fields and fallback for missing times
            if isinstance(data.get("clips"), list):
                data["clips"] = [_normalize_clip_fields(clip) for clip in data["clips"]]

            # Validate against Schema 1
            if not _validate_analysis_json(data):
                if attempt < MAX_RETRY:
                    print(f"[ANALYZER] ⚠️ Validation failed, retrying...")
                    time.sleep(1)
                    continue
                else:
                    raise ValueError("[ANALYZER] ❌ Max retries reached. Invalid JSON structure.")

            print(f"[ANALYZER] ✅ Analysis complete. {data['total_clips']} clips found.")
            print(f"[ANALYZER] Current sequence score: {data['current_sequence_score']}/10")
            print(f"[ANALYZER] Recommended order: {data['recommended_order']}")
            return data

        except json.JSONDecodeError as e:
            print(f"[ANALYZER] ⚠️ JSON parse error: {e}")
            if attempt < MAX_RETRY:
                time.sleep(1)
            else:
                raise ValueError(f"[ANALYZER] ❌ Failed to parse JSON after {MAX_RETRY} attempts")

    # Should never reach here
    raise RuntimeError("[ANALYZER] Unexpected error — all retries exhausted")
