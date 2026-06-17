"""
Audio Tagger — Gemini se audio file ka DEEP analysis lena
- Audio file ko Gemini File API pe upload karo
- AUDIO_TAG_PROMPT ke saath analyze karo (deep subject/genre/acoustic analysis)
- Schema 2 JSON return karo with literal_subject, genre, acoustic_properties
- Analyze ke baad Gemini se file DELETE karo (storage quota bachao — RULE)
- MAX_MODEL_RETRIES from config controls per-model retry count
"""

import json
import os
import time
from google import genai
from config import MAX_MODEL_RETRIES

# ============================================================
# 📝 DEEP AUDIO ANALYSIS PROMPT — Literal Subject + Genre + Acoustic
# ============================================================
AUDIO_TAG_PROMPT = """
You are an expert sound designer and audio forensic analyst AI.

Analyze this audio file with EXTREME precision and depth.
Your goal is to identify EXACTLY what is producing each sound — no vague labels.

## CRITICAL RULES:
1. **literal_subject** — Identify the EXACT real-world source of the sound.
   ❌ BAD: "animal sound", "nature", "impact"
   ✅ GOOD: "wolf howl", "creaky wooden door", "glass bottle shatter on concrete", "diesel engine revving", "thunderclap with rain"
   Be SPECIFIC. If it's a machine, say WHICH machine. If it's an animal, say WHICH animal.
   If you can't identify exactly, describe what it MOST sounds like and note uncertainty.

2. **genre** — What genre/mood category does this sound belong to?
   Choose from: ["horror", "sci-fi", "action", "nature", "urban", "domestic", "industrial", "fantasy", "retro", "ambient", "comedy", "drama", "thriller", "military", "western", "underwater", "space", "abstract"]
   You may assign MULTIPLE genres if the sound fits more than one.

3. **acoustic_properties** — Describe the sound's physical characteristics:
   - Frequency range: "low rumble" / "mid-range" / "high-pitched" / "full spectrum"
   - Texture: "smooth", "grainy", "metallic", "woody", "wet", "dry", "harsh", "soft"
   - Spatial feel: "close", "distant", "echoing", "enclosed", "open air", "directional"
   - Dynamics: "sudden attack", "slow swell", "steady", "pulsing", "decaying"
   - Reverb: "dry", "small room", "large hall", "cathedral", "outdoor"

4. **description** — Write a DETAILED 2-3 sentence description covering:
   - WHAT is making the sound (literal subject)
   - HOW the sound evolves over this segment
   - WHAT emotion or imagery it evokes
   - Example: "A lone wolf howling in a forest at night. The howl starts low and rises sharply, then fades into a mournful echo. Evokes isolation, wilderness, and slight fear."

5. **suggested_scene_types** — 3-5 SPECIFIC scene types where this EXACT sound would be used.
   ❌ BAD: "horror scene", "action moment"
   ✅ GOOD: "werewolf transformation reveal", "haunted forest establishing shot", "survival game night cycle"

6. **label** — Give a snake_case label that includes the literal subject.
   Example: "wolf_howl_lonely", "glass_shatter_floor", "engine_diesel_startup"

Break the audio into meaningful segments based on how the sound CHANGES or EVOLVES.
Rate energy as: building / high / medium / low / fading

Return ONLY valid JSON. No explanation outside JSON.

{
  "filename": "sound_name.mp3",
  "total_duration_sec": <number>,
  "overall_genre": ["horror", "nature"],
  "segments": [
    {
      "label": "wolf_howl_main",
      "start_sec": <number>,
      "end_sec": <number>,
      "literal_subject": "wolf howl",
      "genre": ["horror", "nature"],
      "description": "A lone wolf howling in a forest at night. The howl starts low and rises sharply, then fades into a mournful echo. Evokes isolation, wilderness, and slight fear.",
      "acoustic_properties": {
        "frequency": "mid-to-high rising",
        "texture": "smooth with vibrato",
        "spatial": "distant echoing",
        "dynamics": "slow swell then decay",
        "reverb": "large outdoor"
      },
      "energy": "building",
      "suggested_scene_types": ["werewolf transformation reveal", "haunted forest establishing shot", "survival game night cycle", "lonely character moment in wilderness"]
    }
  ]
}
"""


def get_client():
    """Shared Gemini client. API key config se leta hai."""
    from config import GEMINI_API_KEY, GEMINI_MODEL
    api_key = GEMINI_API_KEY
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "❌ GEMINI_API_KEY not set! Add real key to .env or sidebar."
        )
    return genai.Client(api_key=api_key)


def _validate_audio_json(data: dict) -> bool:
    """Schema 2 ke against audio analysis JSON validate karo (deep fields included)."""
    required = ["filename", "total_duration_sec", "segments"]
    for key in required:
        if key not in data:
            print(f"[TAGGER] ❌ Missing top-level key: {key}")
            return False

    if not isinstance(data["segments"], list) or len(data["segments"]) == 0:
        print("[TAGGER] ❌ segments must be a non-empty list")
        return False

    for seg in data["segments"]:
        # Core required fields
        for key in ["label", "start_sec", "end_sec", "description", "energy", "suggested_scene_types"]:
            if key not in seg:
                print(f"[TAGGER] ❌ Segment missing key: {key}")
                return False
        # Deep analysis fields — warn if missing, but don't fail
        deep_fields = ["literal_subject", "genre", "acoustic_properties"]
        missing_deep = [f for f in deep_fields if f not in seg]
        if missing_deep:
            print(f"[TAGGER] ⚠️ Segment '{seg.get('label','?')}' missing deep fields: {missing_deep} — filling defaults")
            if "literal_subject" not in seg:
                seg["literal_subject"] = seg.get("label", "unknown")
            if "genre" not in seg:
                seg["genre"] = data.get("overall_genre", ["ambient"])
            if "acoustic_properties" not in seg:
                seg["acoustic_properties"] = {}

    return True


class RateLimitExhausted(Exception):
    pass

def tag_audio_file(audio_path: str, status_cb=None) -> dict:
    """
    Ek audio file ko Gemini se analyze karo.
    Returns: Schema 2 JSON dict
    """
    filename = os.path.basename(audio_path)
    print(f"[TAGGER] Analyzing audio: {filename}")
    if status_cb: status_cb("Uploading to Gemini...")
    client = get_client()

    # Step 1: Upload audio to Gemini File API
    print(f"[TAGGER] Uploading audio file...")
    audio_file = client.files.upload(file=audio_path)

    # Wait for processing
    waited = 0
    while audio_file.state == "PROCESSING":
        print(f"[TAGGER] Processing... ({waited}s)")
        time.sleep(2)
        waited += 2
        audio_file = client.files.get(name=audio_file.name)

    if audio_file.state != "ACTIVE":
        raise ValueError(f"[TAGGER] Audio upload failed. State: {audio_file.state}")

    print(f"[TAGGER] Audio uploaded. URI: {audio_file.uri}")

    from config import GEMINI_MODEL, MAX_MODEL_RETRIES
    # User requested fallback: 3.5 -> 2.5 -> 1.5
    MODELS_TO_TRY = [
        GEMINI_MODEL,
        "gemini-2.5-flash",
        "gemini-1.5-flash",
        "gemini-1.5-pro",
        "gemini-2.0-flash"
    ]
    
    # Remove duplicates but keep order
    seen_models = set()
    MODELS_TO_TRY = [m for m in MODELS_TO_TRY if not (m in seen_models or seen_models.add(m))]
    
    max_retries_per_model = MAX_MODEL_RETRIES  # Dynamic from config/Settings UI

    # Step 2: Analyze with Gemini
    data = None
    all_models_failed_429 = True
    
    for model_name in MODELS_TO_TRY:
        if status_cb: status_cb(f"Analyzing with {model_name}...")
        model_failed_due_to_429 = False
        
        for attempt in range(1, max_retries_per_model + 1):
            print(f"[TAGGER] Analysis attempt {attempt}/{max_retries_per_model} with model {model_name}...")

            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[AUDIO_TAG_PROMPT, audio_file],
                    config={"response_mime_type": "application/json"},
                )

                data = json.loads(response.text)

                # Ensure filename is set correctly
                data["filename"] = filename

                if _validate_audio_json(data):
                    print(f"[TAGGER] ✅ Analysis complete using {model_name}. {len(data['segments'])} segments found.")
                    all_models_failed_429 = False
                    break # Success!
                else:
                    if attempt < max_retries_per_model:
                        print("[TAGGER] ⚠️ Validation failed, retrying...")
                        if status_cb: status_cb(f"⚠️ Validation failed on {model_name} ({attempt}/{max_retries_per_model})")
                        time.sleep(2)

            except json.JSONDecodeError as e:
                print(f"[TAGGER] ⚠️ JSON parse error on {model_name}: {e}")
                if attempt < max_retries_per_model:
                    if status_cb: status_cb(f"⚠️ JSON Error on {model_name} ({attempt}/{max_retries_per_model})")
                    time.sleep(2)
            except Exception as e:
                err_str = str(e).lower()
                print(f"[TAGGER] ⚠️ API Error on {model_name}: {e}")
                if "429" in err_str or "resource exhausted" in err_str or "quota" in err_str:
                    model_failed_due_to_429 = True
                    if attempt < max_retries_per_model:
                        msg = f"⚠️ 429 limit on {model_name} ({attempt}/{max_retries_per_model}). Retrying..."
                        print(f"[TAGGER] {msg}")
                        if status_cb: status_cb(msg)
                        time.sleep(5) # small wait before retry
                        continue
                    else:
                        msg = f"🔄 {max_retries_per_model} times 429 hit on {model_name}. Switching model..."
                        print(f"[TAGGER] {msg}")
                        if status_cb: status_cb(msg)
                        break # Break retry loop, try next model
                
                # If not a 429 error, don't trigger model fallback necessarily, just retry
                if attempt < max_retries_per_model:
                    if status_cb: status_cb(f"⚠️ Error on {model_name} ({attempt}/{max_retries_per_model})")
                    time.sleep(2)
                    
        if data and _validate_audio_json(data):
            break # Break model loop, we have valid data
            
        if not model_failed_due_to_429:
            # If the model failed completely for a reason OTHER than 429, we still consider it not a pure 429 exhaustion
            all_models_failed_429 = False

    # Step 3: Delete file from Gemini (storage quota bachao)
    try:
        client.files.delete(name=audio_file.name)
        print(f"[TAGGER] 🗑️ Audio file deleted from Gemini")
    except Exception as e:
        print(f"[TAGGER] ⚠️ Could not delete file: {e}")

    if not data or not _validate_audio_json(data):
        if all_models_failed_429:
            raise RateLimitExhausted("All models exhausted their 429 limits.")
        else:
            raise ValueError(f"[TAGGER] ❌ Failed to analyze after trying all fallback models")
            
    # Rate Limiting: "1mint me 2 bhejo" -> 30s delay between audio tagging
    print("[TAGGER] ⏳ Rate limiting: Waiting 30 seconds before next request...")
    if status_cb: status_cb("✅ Done! Waiting 30s for rate limit...")
    time.sleep(30)
        
    return data
