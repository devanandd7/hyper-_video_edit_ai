# 🎬 HyperEdit AI — Current Reality vs Ideal Vision — FULL COMPARISON

> **Date:** 2026-06-16  
> **Purpose:** Current code ka actual flow vs tumhara ideal vision — gap analysis, implementation plan, AI prompts, examples sab kuch

---

## 📑 INDEX

| # | Section | Page |
|---|---------|------|
| 1 | [EXECUTIVE SUMMARY — Project Kahan Stand Karta Hai](#1-executive-summary) | |
| 2 | [CURRENT vs IDEAL — Side-by-Side Comparison](#2-current-vs-ideal-comparison) | |
| 3 | [THE MISSING PIECE — User Intent / Script](#3-the-missing-piece) | |
| 4 | [AI Kaise Kaam Karega — New Flow Step-by-Step](#4-new-ai-flow) | |
| 5 | [New Prompt Architecture — EXACT PROMPTS](#5-new-prompt-architecture) | |
| 6 | [7-Dimension Scoring System](#6-7-dimension-scoring) | |
| 7 | [Script Generation Flow](#7-script-generation) | |
| 8 | [STAGE-by-STAGE Implementation Plan](#8-implementation-plan) | |
| 9 | [JSON Output Schema — New Format](#9-new-json-schema) | |
| 10 | [Frontend Changes Needed](#10-frontend-changes) | |
| 11 | [Backend Changes Needed](#11-backend-changes) | |
| 12 | [Complete Example — Input → Output](#12-complete-example) | |
| 13 | [File-by-File Changes Summary](#13-file-changes) | |
| 14 | [YouTube Content Strategy](#14-youtube-content) | |

---

## 1. EXECUTIVE SUMMARY

### 🔴 Project CURRENT Stand:

```
USER → Upload clips → Gemini analyze (NO CONTEXT) → Generic output
                                                          ↓
                                             "high-angle tension", "wide establishing"
                                             ⚠️ AI ko pata nahi kya chahiye
```

**Problem:** Gemini ko sirf video diya jaata hai — use pata nahi:
- Yeh cinematic emotional video hai ki vlog?
- Story kya hai?
- Audience kaun hai (Instagram Reels / YouTube / TikTok)?
- Duration target kya hai?
- Hook strong chahiye ya informative?

**Result:** Generic analysis — scene types, shot descriptions, mood words — lekin **actionable decisions nahi** (yeh clip rakho, yeh hatao, yeh pehle aana chahiye).

### 🟢 Project IDEAL Stand:

```
USER INTENT (50 words) → Script → Smart Analysis → Auto Filter → FFmpeg
     ↓                      ↓           ↓              ↓            ↓
  "emotional        Story structure  hook_score     keep=true    Trim + 
   student video,    with roles:     9/10 → keep    clips only    Sequence
   Instagram,        HOOK, CONFLICT, 2/10 → reject                + Concat
   60s, strong hook" CLIMAX, LOOP"
```

### 📊 Current Scorecard:

| Capability | Current | Ideal | Gap |
|-----------|---------|-------|-----|
| **User Intent Input** | ❌ Nahi hai | ✅ 50-word intent | 🔴 CRITICAL |
| **Script/Story Role** | ❌ Nahi hai | ✅ HOOK/CONFLICT/CLIMAX/LOOP | 🔴 CRITICAL |
| **Hook Score (0-10)** | ⚠️ `hook_potential` exists | ✅ Full 7-dimension scoring | 🟡 PARTIAL |
| **Auto Reject Clips** | ❌ Nahi hai | ✅ Python auto-filter | 🔴 MISSING |
| **Redundancy Detection** | ❌ Nahi hai | ✅ Duplicate reject | 🔴 MISSING |
| **Trim Timestamps** | ✅ `best_segment` exists | ✅ FFmpeg-ready timestamps | 🟢 EXISTS |
| **Energy Level** | ✅ `energy_level` exists | ✅ with dead=reject | 🟢 EXISTS |
| **Multi-clip Analysis** | ✅ Per-clip queue | ✅ With cross-clip context | 🟡 PARTIAL |
| **FFmpeg Assembly** | ✅ Works | ✅ Works | 🟢 GOOD |
| **Text-Driven Editing** | ⚠️ Script chat only | ✅ JSON edit → FFmpeg re-run | 🟡 PARTIAL |
| **Audio Matching** | ✅ ChromaDB | ✅ ChromaDB | 🟢 GOOD |

**Overall:** 40% complete. Core pipeline works but completely MISSING the **User Intent → Script → Smart Scoring → Auto Filter** chain.

---

## 2. CURRENT vs IDEAL COMPARISON

### 2.1 Flow Comparison

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       CURRENT FLOW                                      │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  [User] ──Upload──▶ [temp/] ──Compress──▶ [Gemini Upload]              │
│                                                  │                      │
│                                                  ▼                      │
│                          ┌──────────────────────────────────────┐      │
│                          │  ANALYSIS_PROMPT (static, no context) │      │
│                          │  "You are a world-class               │      │
│                          │   cinematographer..."                 │      │
│                          │                                      │      │
│                          │  ⚠️ NO USER INTENT                    │      │
│                          │  ⚠️ NO STORY STRUCTURE               │      │
│                          │  ⚠️ NO PLATFORM/TARGET INFO          │      │
│                          └──────────────────┬───────────────────┘      │
│                                             │                          │
│                                             ▼                          │
│                          ┌──────────────────────────────────────┐      │
│                          │  GENERIC JSON OUTPUT                  │      │
│                          │  {                                     │      │
│                          │    "clips": [{                         │      │
│                          │      "shot_type": "high-angle",       │      │
│                          │      "emotion": "tension",            │      │
│                          │      "mood": "dramatic",              │      │
│                          │      "hook_potential": 8,  ← generic  │      │
│                          │      "best_segment": "00:30-00:38"    │      │
│                          │    }]                                 │      │
│                          │  }                                    │      │
│                          └──────────────────┬───────────────────┘      │
│                                             │                          │
│                                             ▼                          │
│                          [Sequencer] ──Reorder──▶ [FFmpeg] ──▶ Output │
│                                                                         │
│  ❌ AI doesn't know WHAT to prioritize                                 │
│  ❌ No auto-rejection of bad clips                                     │
│  ❌ Generic scoring, not context-aware                                 │
└─────────────────────────────────────────────────────────────────────────┘


┌─────────────────────────────────────────────────────────────────────────┐
│                        IDEAL FLOW                                        │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  STAGE 0: USER INTENT (30 seconds, text only)                           │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │ User likhta hai:                                              │      │
│  │ "Emotional student video about unemployed struggle.           │      │
│  │  Platform: Instagram Reels. Duration: 60 seconds.             │      │
│  │  Strong hook in first 3 seconds. Emotional arc:               │      │
│  │  despair → hope → determination."                             │      │
│  └──────────────────────────────────────────────────────────────┘      │
│                              │                                          │
│                              ▼                                          │
│  STAGE 1: SMART ANALYSIS (Gemini, ONE CALL)                            │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │  NEW SMART_ANALYSIS_PROMPT = USER_INTENT + VIDEO + CONTEXT    │      │
│  │                                                               │      │
│  │  Gemini ab jaanta hai:                                        │      │
│  │  ✓ Yeh emotional student video hai                            │      │
│  │  ✓ Instagram Reels (vertical, fast-paced)                     │      │
│  │  ✓ 60 second target                                          │      │
│  │  ✓ Strong hook chahiye pehle 3 sec mein                       │      │
│  │  ✓ Story arc: despair → hope → determination                 │      │
│  │                                                               │      │
│  │  OUTPUT (per clip):                                           │      │
│  │  {                                                            │      │
│  │    "clip_id": 1,                                              │      │
│  │    "source": "VID_1.mp4",                                     │      │
│  │    "timestamp": "00:30-00:38",                                │      │
│  │    "hook_score": 9,        ← CONTEXT-AWARE                    │      │
│  │    "emotional_intensity": 8,                                  │      │
│  │    "shot_quality_score": 7,                                   │      │
│  │    "story_role": "HOOK",    ← AI DECIDES                      │      │
│  │    "energy_level": "peak",                                    │      │
│  │    "trim_to": "00:31-00:37", ← FFmpeg-ready                   │      │
│  │    "keep": true,             ← AI DECIDES                     │      │
│  │    "reject_reason": null,                                     │      │
│  │    "duplicate_of": null                                       │      │
│  │  }                                                            │      │
│  └──────────────────────────────────────────────────────────────┘      │
│                              │                                          │
│                              ▼                                          │
│  STAGE 2: AUTO FILTER (Python, ZERO AI tokens)                         │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │  Rules (pure Python, no Gemini):                              │      │
│  │                                                               │      │
│  │  if clip.hook_score < 5 AND clip.story_role != "HOOK":       │      │
│  │      REJECT ("low hook, not essential")                       │      │
│  │                                                               │      │
│  │  if clip.energy_level == "dead":                              │      │
│  │      REJECT ("no energy")                                     │      │
│  │                                                               │      │
│  │  if clip.duplicate_of is not None:                            │      │
│  │      REJECT ("duplicate of clip #X")                          │      │
│  │                                                               │      │
│  │  if clip.keep == false:                                       │      │
│  │      REJECT (clip.reject_reason)                              │      │
│  │                                                               │      │
│  │  KEPT CLIPS → sort by story_role order:                      │      │
│  │  [HOOK, SETUP, CONFLICT, CLIMAX, RESOLUTION, LOOP]           │      │
│  └──────────────────────────────────────────────────────────────┘      │
│                              │                                          │
│                              ▼                                          │
│  STAGE 3: FFmpeg EXECUTION (zero AI)                                   │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │  For each kept clip:                                          │      │
│  │    ffmpeg -ss {trim_to.start} -to {trim_to.end}               │      │
│  │           -i {source} -c:v libx264 -c:a aac clip_N.mp4       │      │
│  │                                                               │      │
│  │  Concat all clips in story_role order                        │      │
│  │  → final_output.mp4                                          │      │
│  └──────────────────────────────────────────────────────────────┘      │
│                              │                                          │
│                              ▼                                          │
│  STAGE 4: TEXT EDIT (optional, user-driven, zero AI)                   │
│  ┌──────────────────────────────────────────────────────────────┐      │
│  │  User: "Mirror shot ko pehle rakho, bed scene 3 second karo" │      │
│  │         ↓                                                     │      │
│  │  Python: JSON mein reorder + trim update                     │      │
│  │         ↓                                                     │      │
│  │  FFmpeg: re-run with updated JSON                             │      │
│  │                                                               │      │
│  │  🎯 ZERO Gemini tokens — sirf FFmpeg                          │      │
│  └──────────────────────────────────────────────────────────────┘      │
│                                                                         │
│  TOKEN COST: Stage 0+1 = one-time 30k tokens                           │
│              Stage 2+3+4 = ZERO tokens                                 │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. THE MISSING PIECE

### Current Code Mein Kya Nahin Hai:

| Missing Feature | Current State | Why It Matters |
|----------------|---------------|----------------|
| **User Intent Input** | ❌ None | Gemini ko context nahi → generic output |
| **Script/Story Role** | ❌ None | AI clip ko story mein fit nahi kar sakta |
| **Platform Target** | ❌ None | Instagram ka pacing ≠ YouTube ka pacing |
| **Auto-Reject Logic** | ❌ None | User ko manually decide karna padta hai |
| **Redundancy Detection** | ❌ None | Same shot dono videos mein → duplicate |
| **7-Dimension Scoring** | ⚠️ Partial (3/7) | Incomplete decision data |
| **Text-Driven Re-edit** | ⚠️ Script chat only | Natural language → FFmpeg full flow missing |

### Current Code Mein Kya Hai (Jo Reuse Hoga):

| Existing Feature | Status | Notes |
|-----------------|--------|-------|
| Video upload + compress | ✅ | Keep as-is |
| Gemini File API integration | ✅ | Keep, change prompt only |
| JSON extraction + validation | ✅ | Keep, extend schema |
| FFmpeg cut + concat | ✅ | Keep, minor fixes needed |
| ChromaDB audio search | ✅ | Keep as-is |
| Timeline UI | ✅ | Extend with scoring display |
| Sequencer | ✅ | Replace with story_role ordering |
| Settings / API key | ✅ | Keep as-is |

---

## 4. NEW AI FLOW

### Complete Flow with All 4 Stages:

```
╔══════════════════════════════════════════════════════════════════╗
║                    HYPEREDIT AI v3.0 FLOW                        ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ STAGE 0: USER INTENT CAPTURE                              │    ║
║  │─────────────────────────────────────────────────────────│    ║
║  │ INPUT:  Natural language text from user                   │    ║
║  │                                                           │    ║
║  │ Fields captured:                                          │    ║
║  │   • content_type: "emotional" | "cinematic" | "vlog"     │    ║
║  │   • platform: "instagram" | "youtube" | "tiktok"         │    ║
║  │   • duration_target: seconds                              │    ║
║  │   • emotional_arc: "despair→hope→determination"           │    ║
║  │   • hook_requirement: "strong first 3 seconds"            │    ║
║  │   • music_vibe: "cinematic orchestral" | "lofi beats"    │    ║
║  │   • pacing: "fast" | "medium" | "slow"                   │    ║
║  │                                                           │    ║
║  │ ⚡ ZERO AI tokens — user fills form / free text           │    ║
║  └──────────────────────────┬──────────────────────────────┘    ║
║                             │                                    ║
║                             ▼                                    ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ STAGE 1: SMART ANALYSIS (Gemini, ONE CALL)                │    ║
║  │─────────────────────────────────────────────────────────│    ║
║  │ INPUT TO GEMINI:                                          │    ║
║  │   1. User Intent (from Stage 0)                           │    ║
║  │   2. ALL Video files (uploaded to Gemini File API)        │    ║
║  │   3. NEW SMART PROMPT (context-aware)                     │    ║
║  │                                                           │    ║
║  │ GEMINI TASK:                                              │    ║
║  │   • Watch ALL videos together                             │    ║
║  │   • Understand user intent                                │    ║
║  │   • Score EVERY detectable scene on 7 dimensions          │    ║
║  │   • Assign story roles (HOOK/SETUP/CONFLICT/CLIMAX/...)  │    ║
║  │   • Flag duplicates across videos                        │    ║
║  │   • Recommend exact trim points                           │    ║
║  │   • Decide keep/reject per clip                           │    ║
║  │                                                           │    ║
║  │ TOKENS: ~30k (one-time)                                   │    ║
║  │ TIME: ~20-40 seconds                                      │    ║
║  └──────────────────────────┬──────────────────────────────┘    ║
║                             │                                    ║
║                             ▼                                    ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ STAGE 2: AUTO FILTER (Python, ZERO tokens)                │    ║
║  │─────────────────────────────────────────────────────────│    ║
║  │ RULES:                                                    │    ║
║  │                                                           │    ║
║  │ 1. REJECT if energy_level == "dead"                       │    ║
║  │ 2. REJECT if hook_score < 5 AND story_role != "HOOK"     │    ║
║  │    (HOOK role is special — even medium hook score ok)    │    ║
║  │ 3. REJECT if keep == false (AI's explicit decision)      │    ║
║  │ 4. REJECT if duplicate_of != null (keep stronger)         │    ║
║  │ 5. REJECT if total_duration > target_duration             │    ║
║  │    (trim lowest-scored clips first)                       │    ║
║  │                                                           │    ║
║  │ ORDERING:                                                 │    ║
║  │   Sort kept clips by: story_role → hook_score DESC       │    ║
║  │   Standard order: HOOK → SETUP → CONFLICT →              │    ║
║  │                   CLIMAX → RESOLUTION → LOOP              │    ║
║  │                                                           │    ║
║  │ OUTPUT: filtered_clips[] with final order + timestamps    │    ║
║  └──────────────────────────┬──────────────────────────────┘    ║
║                             │                                    ║
║                             ▼                                    ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ STAGE 3: FFmpeg EXECUTION (ZERO tokens)                   │    ║
║  │─────────────────────────────────────────────────────────│    ║
║  │ For each clip in filtered_clips:                          │    ║
║  │   1. ffmpeg trim by trim_to timestamps                   │    ║
║  │   2. Add transition if specified                          │    ║
║  │   3. Concat all in order                                  │    ║
║  │   4. Optional: Add background audio from ChromaDB        │    ║
║  │                                                           │    ║
║  │ OUTPUT: final_video.mp4 (ready to export)                 │    ║
║  └──────────────────────────┬──────────────────────────────┘    ║
║                             │                                    ║
║                             ▼                                    ║
║  ┌─────────────────────────────────────────────────────────┐    ║
║  │ STAGE 4: TEXT-DRIVEN RE-EDIT (ZERO tokens)                │    ║
║  │─────────────────────────────────────────────────────────│    ║
║  │ User types natural language edit:                         │    ║
║  │   "mirror shot ko pehle lao"                              │    ║
║  │   "bed scene 3 second karo"                               │    ║
║  │   "hook ke baad fade transition lagao"                    │    ║
║  │                                                           │    ║
║  │ Python parses intent → updates filtered_clips JSON        │    ║
║  │ FFmpeg re-runs with updated JSON                          │    ║
║  │                                                           │    ║
║  │ 🎯 NO Gemini call — sirf Python + FFmpeg                  │    ║
║  └─────────────────────────────────────────────────────────┘    ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

---

## 5. NEW PROMPT ARCHITECTURE

### 5.1 Current Prompt (ANALYSIS_PROMPT in analyzer.py)

```python
# CURRENT — 121 lines, NO user context
ANALYSIS_PROMPT = """You are a world-class cinematographer AND choreographer AI.
You are analyzing raw footage for a professional short-form video edit.
...
"""
# ⚠️ PROBLEM: Static prompt — Gemini doesn't know:
#   - What kind of video this is
#   - Who the audience is
#   - What emotional arc is needed
#   - What to prioritize
```

### 5.2 NEW Prompt — Dynamic, Context-Aware

```python
# NEW — Dynamic prompt built from User Intent
def build_smart_analysis_prompt(user_intent: dict) -> str:
    """
    User intent ke hisaab se DYNAMIC prompt build karta hai.
    Har video ke liye different prompt — context-specific.
    """
    
    content_type = user_intent.get("content_type", "general")
    platform = user_intent.get("platform", "instagram")
    duration_target = user_intent.get("duration_target", 60)
    emotional_arc = user_intent.get("emotional_arc", "")
    hook_requirement = user_intent.get("hook_requirement", "")
    music_vibe = user_intent.get("music_vibe", "")
    pacing = user_intent.get("pacing", "medium")
    
    # Platform-specific instructions
    platform_guide = {
        "instagram": "Instagram Reels: Vertical format mindset. First 3 seconds MUST hook. Fast pacing. Maximum emotional impact in minimum time. Cut ruthlessly.",
        "youtube": "YouTube Shorts: Can be slightly slower build. Hook within 5 seconds. More room for context/setup. End with strong CTA moment.",
        "tiktok": "TikTok: Ultra-fast pacing. Hook in 1 second. Trend-aware. Jump cuts. Pattern interrupt every 3-5 seconds. Loop-friendly ending."
    }.get(platform, "")
    
    # Content-type instructions
    content_guide = {
        "emotional": "EMOTIONAL STORYTELLING: Prioritize facial expressions, eye contact, vulnerable moments. Close-ups > wide shots. Silence/breathing moments are powerful. Build emotional arc gradually.",
        "cinematic": "CINEMATIC: Prioritize visual composition, lighting, camera movement. Wide establishing shots + intimate close-ups. Slow-motion moments. Color-rich scenes.",
        "vlog": "VLOG STYLE: Prioritize authenticity, direct camera address, natural lighting. Jump cuts for energy. Handheld feel is acceptable. Personality over perfection.",
        "educational": "EDUCATIONAL: Prioritize clarity. Text overlays, demonstrations, clear framing. Steady shots. Good lighting on subject. B-roll that supports the point."
    }.get(content_type, "")
    
    # Build emotional arc guidance
    arc_guide = ""
    if emotional_arc:
        stages = emotional_arc.split("→")
        arc_guide = f"EMOTIONAL ARC: {emotional_arc}\n"
        arc_guide += "Assign story roles that follow this arc:\n"
        role_map = {
            0: "HOOK", 1: "SETUP", 2: "CONFLICT", 
            3: "CLIMAX", 4: "RESOLUTION", 5: "LOOP"
        }
        for i, stage in enumerate(stages):
            if i < len(role_map):
                arc_guide += f"  • {stage.strip()} → {role_map[i]}\n"
    
    prompt = f"""You are a world-class VIDEO EDITOR AI with deep understanding of human psychology, storytelling, and platform-specific content strategy.

## CONTEXT — THIS IS WHAT THE CREATOR WANTS:
- **Content Type:** {content_type.upper()} video
- **Platform:** {platform.upper()}
- **Target Duration:** {duration_target} seconds
- **Hook Requirement:** {hook_requirement or 'Strong hook in first 3 seconds'}
- **Music/SFX Vibe:** {music_vibe or 'Match the emotional tone'}
- **Pacing:** {pacing.upper()}
- **Emotional Arc:** {emotional_arc or 'Natural flow'}

## PLATFORM RULES:
{platform_guide}

## CONTENT RULES:
{content_guide}

{arc_guide}

## YOUR TASK:
Analyze ALL provided video files TOGETHER as a set. You are creating ONE cohesive short video.

For EVERY detectable scene/angle change in ALL videos, provide complete analysis:

### 1. SCENE DETECTION
Detect every scene change. Each scene = one clip entry. Look for:
- Camera angle changes
- Subject/location changes  
- Lighting changes
- Action/movement changes
- Audio/music changes (if audible)

### 2. 7-DIMENSION SCORING (score 0-10 for each):

**a) hook_score (0-10):** How likely does this clip hook a viewer in the first 3 seconds?
- 9-10: Face visible, strong expression, unexpected element, immediate emotional grab
- 7-8: Interesting visual, good energy, engaging but not shocking
- 5-6: Decent content, viewer might stay if already interested
- 3-4: Generic shot, no hook element
- 0-2: Boring, no reason to keep watching

**b) emotional_intensity (0-10):** Raw emotional power in this moment
- Consider: facial expressions, body language, voice tone, silence, eye contact
- For {content_type} content: {"prioritize vulnerable/authentic emotional moments" if content_type == "emotional" else "prioritize energetic/engaging moments"}

**c) shot_quality (0-10):** Cinematic/visual quality
- High: Low angle, rule of thirds, good lighting, shallow depth of field, golden hour
- Medium: Eye level, decent lighting, standard composition
- Low: Top-down, bad lighting, shaky, cluttered background

**d) story_fit (0-10):** How well does this clip serve the emotional arc?
- Does it advance the story?
- Does it match the "{emotional_arc}" arc stage it would fit in?
- Is it RELEVANT to the core message?

**e) energy_level (0-10):** Raw energy/action in the clip
- 9-10: Peak action, intense movement, high emotion
- 7-8: High energy, clear activity
- 5-6: Moderate, normal activity
- 3-4: Low energy, slow movement
- 0-2: Dead/still, no energy at all

**f) uniqueness_score (0-10):** How unique is this shot compared to other clips?
- 9-10: Completely unique angle/moment not seen elsewhere
- 5-8: Similar to others but distinct
- 0-4: Nearly identical to another clip (mark as duplicate!)

**g) transition_potential (0-10):** How well can this clip transition from/to other clips?
- 9-10: Clean start and end, natural cut points, match-cut potential
- 5-8: Workable transitions
- 0-4: Awkward start/end, hard to transition smoothly

### 3. STORY ROLE ASSIGNMENT
Assign ONE story role per clip:
- **HOOK:** First 3-5 seconds of final video. Must grab attention instantly.
- **SETUP:** Establish context, introduce subject/situation
- **BUILD:** Building tension/anticipation
- **CONFLICT:** The core struggle/problem moment
- **CLIMAX:** Peak emotional/action moment
- **RESOLUTION:** Resolution, relief, or lesson learned
- **LOOP:** Ending that connects back to hook (for replay value)
- **B-ROLL:** Supporting footage, cutaway shots
- **REJECT:** This clip should NOT be used (explain why in reject_reason)

### 4. DECISION FIELDS:

- **keep:** true/false — Should this clip be in the final video?
  - false IF: boring, redundant, off-topic, bad quality, or doesn't serve the emotional arc
  
- **reject_reason:** If keep=false, explain WHY in 5-10 words
  - Examples: "low energy, no emotional content", "duplicate of clip #3 but worse angle", "off-topic, doesn't fit emotional arc"

- **duplicate_of:** If this clip is essentially the same as another clip, put that clip's ID here. Keep the BETTER version.

- **trim_to:** The EXACT best segment to use — {{"start": "MM:SS", "end": "MM:SS"}}
  - For {platform}: {"keep clips 2-8 seconds" if platform in ["instagram","tiktok"] else "keep clips 3-15 seconds"} 
  - Pick the moment with maximum emotional/story impact
  - Start and end should be clean cut points (not mid-word or mid-movement)

- **transition_in:** How to enter this clip: "hard cut" | "fade in 0.3s" | "dip to black" | "blur reveal"
- **transition_out:** How to exit this clip: "hard cut" | "fade out 0.3s" | "dip to black" | "blur to next"

### 5. DESCRIPTION FIELDS:
- **description:** 1-2 sentence editor's note — what's happening + why it works (or doesn't)
- **caption_idea:** If this clip were used, what text overlay would work? (for {platform})
- **sfx_suggestion:** What sound effect or music moment would elevate this clip?

## FINAL OUTPUT:
Return ONLY valid JSON. TOTAL video duration from all kept clips should be close to {duration_target} seconds.

## IMPORTANT RULES:
1. If two clips show the same thing, KEEP the better one, REJECT the other
2. HOOK must be first — choose the SINGLE best hook from all clips
3. Reject any clip that doesn't serve the "{emotional_arc}" arc
4. Total duration of kept clips should be close to {duration_target}s
5. Every rejected clip MUST have a reject_reason
6. trim_to timestamps must be concrete and FFmpeg-ready

Return this exact JSON structure:
{{
  "project_understanding": "2-3 sentences showing you understood the intent",
  "total_clips_found": <number>,
  "clips_kept": <number>,
  "clips_rejected": <number>,
  "final_duration_estimate": "<seconds>s",
  "story_structure": ["HOOK name", "SETUP name", "CONFLICT name", "CLIMAX name", "RESOLUTION name", "LOOP name"],
  "clips": [
    {{
      "id": 1,
      "source_file": "VID_1.mp4",
      "start": "MM:SS",
      "end": "MM:SS",
      "description": "what's happening",
      "hook_score": 9,
      "emotional_intensity": 8,
      "shot_quality": 7,
      "story_fit": 9,
      "energy_level": 8,
      "uniqueness_score": 5,
      "transition_potential": 7,
      "story_role": "HOOK",
      "keep": true,
      "reject_reason": null,
      "duplicate_of": null,
      "trim_to": {{"start": "MM:SS", "end": "MM:SS"}},
      "transition_in": "hard cut",
      "transition_out": "fade out 0.3s",
      "caption_idea": "text for overlay",
      "sfx_suggestion": "sound effect name",
      "shot_type": "close-up|wide|etc",
      "emotion": "primary emotion",
      "mood": "overall mood",
      "camera_angle": "description",
      "lighting": "description",
      "color_palette": "description"
    }}
  ],
  "editor_notes": "3-4 sentence overall editorial guidance",
  "alternative_approaches": ["idea 1", "idea 2"]
}}
"""
    return prompt
```

### 5.3 Prompt Comparison — Current vs New

| Aspect | Current Prompt | New Prompt |
|--------|---------------|------------|
| **Length** | 121 lines | ~180 lines (dynamic) |
| **Context** | ❌ None | ✅ User intent injected |
| **Scoring** | 2 scores (hook_potential, flag_priority) | 7 scores with platform context |
| **Story** | ❌ None | ✅ HOOK/SETUP/CONFLICT/CLIMAX/etc |
| **Rejection** | ❌ None | ✅ keep/reject + reason + duplicate |
| **Platform** | ❌ None | ✅ Platform-specific rules |
| **Arc** | ❌ None | ✅ Emotional arc guidance |
| **Dynamic** | ❌ Static | ✅ Built from user intent per request |
| **Trim** | best_segment (4-8s) | trim_to (platform-aware duration) |

---

## 6. 7-DIMENSION SCORING

### Current vs New Scoring:

```
CURRENT SCORING (3 dimensions):
┌─────────────────────────────────────────────────────┐
│  hook_potential  (1-10)   ← generic                 │
│  flag_priority   (1-3)    ← generic                 │
│  energy_level    (text)   ← subjective              │
└─────────────────────────────────────────────────────┘

NEW SCORING (7 dimensions, 0-10 each):
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│  1. hook_score          → "Will this stop the scroll?"       │
│  2. emotional_intensity → "Raw emotional power?"             │
│  3. shot_quality        → "Is it cinematic/good looking?"    │
│  4. story_fit           → "Does it serve the emotional arc?" │
│  5. energy_level        → "How much raw energy/action?"      │
│  6. uniqueness_score    → "Is this unique or duplicate?"     │
│  7. transition_potential→ "Can it transition smoothly?"      │
│                                                              │
│  COMPOSITE SCORE = weighted average:                         │
│    (hook×0.25 + emotion×0.20 + quality×0.15                 │
│     + story×0.20 + energy×0.10 + unique×0.05 + trans×0.05)  │
│                                                              │
│  AUTO-REJECT THRESHOLDS:                                     │
│    composite < 4.0  → REJECT                                 │
│    energy < 2       → REJECT (dead clips)                    │
│    uniqueness < 3   → REJECT (duplicate, keep stronger)      │
│    story_fit < 3    → REJECT (doesn't serve arc)             │
└──────────────────────────────────────────────────────────────┘
```

### Python Implementation (Stage 2 — Auto Filter):

```python
# NEW FILE: video_module/filter.py

CLIP_WEIGHTS = {
    "hook_score": 0.25,
    "emotional_intensity": 0.20,
    "shot_quality": 0.15,
    "story_fit": 0.20,
    "energy_level": 0.10,
    "uniqueness_score": 0.05,
    "transition_potential": 0.05,
}

STORY_ROLE_ORDER = {
    "HOOK": 0,
    "SETUP": 1,
    "BUILD": 2,
    "CONFLICT": 3,
    "CLIMAX": 4,
    "RESOLUTION": 5,
    "LOOP": 6,
    "B-ROLL": 7,
    "REJECT": 99,
}

def calculate_composite_score(clip: dict) -> float:
    """7 dimensions ka weighted composite score."""
    score = 0.0
    for key, weight in CLIP_WEIGHTS.items():
        value = clip.get(key, 5)  # default 5 if missing
        score += value * weight
    return round(score, 2)


def auto_filter_clips(clips: list[dict], target_duration: int = 60) -> dict:
    """
    STAGE 2: Auto-filter clips based on 7-dimension scores.
    ZERO AI tokens — pure Python logic.
    
    Returns: {
        "kept": [...],
        "rejected": [...],
        "total_duration": seconds,
        "filter_log": [...]
    }
    """
    log = []
    kept = []
    rejected = []
    
    for clip in clips:
        clip["composite_score"] = calculate_composite_score(clip)
        reasons = []
        
        # Rule 1: Energy check
        if clip.get("energy_level", 5) < 2:
            reasons.append("dead energy — no viewer engagement possible")
        
        # Rule 2: Composite threshold
        if clip["composite_score"] < 4.0:
            reasons.append(f"low composite score ({clip['composite_score']})")
        
        # Rule 3: Uniqueness/Duplicate
        if clip.get("uniqueness_score", 5) < 3:
            reasons.append("near-duplicate content")
        if clip.get("duplicate_of"):
            reasons.append(f"marked as duplicate of clip #{clip['duplicate_of']}")
        
        # Rule 4: Story fit
        if clip.get("story_fit", 5) < 3:
            reasons.append("doesn't fit the emotional arc")
        
        # Rule 5: AI's explicit decision
        if clip.get("keep") == False:
            ai_reason = clip.get("reject_reason", "AI marked for rejection")
            reasons.append(f"AI decision: {ai_reason}")
        
        # Rule 6: Story role is REJECT
        if clip.get("story_role") == "REJECT":
            reasons.append("AI assigned REJECT role")
        
        if reasons:
            clip["reject_reasons"] = reasons
            rejected.append(clip)
            log.append(f"❌ Clip #{clip['id']} REJECTED: {'; '.join(reasons)}")
        else:
            kept.append(clip)
            log.append(f"✅ Clip #{clip['id']} KEPT: score={clip['composite_score']}, role={clip.get('story_role', '?')}")
    
    # Sort kept clips by story_role order, then by composite_score (DESC)
    kept.sort(key=lambda c: (
        STORY_ROLE_ORDER.get(c.get("story_role", "B-ROLL"), 99),
        -c["composite_score"]
    ))
    
    # Trim to target duration
    total_dur = 0
    final_kept = []
    for clip in kept:
        trim = clip.get("trim_to", {})
        start_pts = _parse_timestamp(trim.get("start", "0:00"))
        end_pts = _parse_timestamp(trim.get("end", "0:10"))
        clip_dur = end_pts - start_pts
        
        if total_dur + clip_dur <= target_duration + 5:  # 5s buffer
            final_kept.append(clip)
            total_dur += clip_dur
        else:
            log.append(f"⏭️ Clip #{clip['id']} SKIPPED: would exceed target duration ({target_duration}s)")
    
    return {
        "kept": final_kept,
        "rejected": rejected,
        "total_duration": round(total_dur, 1),
        "target_duration": target_duration,
        "filter_log": log,
        "summary": f"Kept {len(final_kept)}/{len(clips)} clips | Duration: {total_dur}s/{target_duration}s | Rejected: {len(rejected)}"
    }


def _parse_timestamp(ts: str) -> float:
    """MM:SS → seconds"""
    parts = ts.strip().split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return 0
```

---

## 7. SCRIPT GENERATION

### Script Kaise Generate Hoga:

```
USER INTENT (50 words)
    ↓
┌──────────────────────────────────────────────────────┐
│ SCRIPT GENERATOR (Gemini, ONE CALL, ~5k tokens)      │
│                                                      │
│ Prompt: "Based on this user intent, generate a       │
│          short video script with story structure,    │
│          emotional beats, and clip requirements."    │
│                                                      │
│ Output:                                              │
│ {                                                    │
│   "script_title": "The Unemployed Struggle",         │
│   "story_structure": {                               │
│     "HOOK": "Close-up of mirror — 'Kab Lagegi JOB?'",│
│     "SETUP": "Wide shot of empty room, alarm clock", │
│     "CONFLICT": "Scrolling job apps, rejections",    │
│     "CLIMAX": "Breaking point — throwing phone",     │
│     "RESOLUTION": "Bed scene — calm, determined",    │
│     "LOOP": "Back to mirror — now smiling"           │
│   },                                                 │
│   "clip_requirements": [                             │
│     {"role": "HOOK", "type": "mirror_closeup",       │
│      "duration": "3-5s", "emotion": "despair"},      │
│     {"role": "CONFLICT", "type": "phone_scroll",     │
│      "duration": "5-8s", "emotion": "frustration"},  │
│     ...                                              │
│   ],                                                 │
│   "emotional_beats": [                               │
│     "0-5s: Confusion (what's happening?)",            │
│     "5-15s: Empathy (I've been there)",               │
│     "15-30s: Tension (will they make it?)",           │
│     "30-45s: Release (there's hope)",                 │
│     "45-60s: Inspiration (I can do this too)"         │
│   ]                                                  │
│ }                                                    │
└──────────────────────┬───────────────────────────────┘
                       │
                       ▼
         THIS SCRIPT FEEDS INTO STAGE 1
         (Smart Analysis Prompt gets script context)
                       │
                       ▼
         Gemini analyzes clips AGAINST the script
         "Does this mirror shot match the HOOK requirement?"
         "Is this phone_scroll emotional enough for CONFLICT?"
```

### Script Generation Prompt:

```python
SCRIPT_GENERATION_PROMPT = """You are a professional short-form video scriptwriter specializing in {platform} content.

Based on the creator's intent below, generate a complete video script:

CREATOR INTENT:
{user_intent}

TARGET PLATFORM: {platform}
TARGET DURATION: {duration_target} seconds

Generate a script that includes:

1. STORY STRUCTURE — Specific scene descriptions for each role:
   - HOOK (first 3-5 seconds): What visual will STOP the scroll?
   - SETUP: How to establish context quickly
   - CONFLICT: The core tension/problem
   - CLIMAX: Peak emotional moment
   - RESOLUTION: How it resolves
   - LOOP: Ending that connects back to beginning

2. CLIP REQUIREMENTS — For each story role, describe:
   - What type of shot is needed (close-up, wide, POV, etc.)
   - Ideal duration
   - Required emotion/tone
   - Any specific visual elements needed

3. EMOTIONAL BEATS — How the viewer should feel at each stage:
   - Timeline of emotional journey (0-5s, 5-15s, etc.)

4. AUDIO SUGGESTIONS:
   - Music vibe
   - Key SFX moments
   - When silence would be powerful

Return ONLY valid JSON."""
```

---

## 8. IMPLEMENTATION PLAN

### STAGE-by-STAGE Implementation:

```
┌─────────────────────────────────────────────────────────────────┐
│                     IMPLEMENTATION ROADMAP                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  PHASE 1: USER INTENT CAPTURE (2-3 hours)                        │
│  ─────────────────────────────────────                           │
│  Files: index.html, app.py                                       │
│                                                                  │
│  [ ] 1.1 Add Intent input UI in right panel                     │
│  [ ] 1.2 Create /api/intent/save endpoint                        │
│  [ ] 1.3 Create /api/script/generate endpoint                   │
│  [ ] 1.4 Store intent in S.userIntent (frontend state)          │
│                                                                  │
│  PHASE 2: NEW PROMPT + ANALYSIS (4-5 hours)                      │
│  ─────────────────────────────────────                           │
│  Files: video_module/analyzer.py (major rewrite)                 │
│                                                                  │
│  [ ] 2.1 Create build_smart_analysis_prompt(user_intent)         │
│  [ ] 2.2 Update /api/video/analyze to accept user_intent        │
│  [ ] 2.3 Extend JSON validation for new schema                   │
│  [ ] 2.4 Test with real videos + intent combinations            │
│                                                                  │
│  PHASE 3: AUTO FILTER (2-3 hours)                                │
│  ─────────────────────────────────────                           │
│  Files: NEW video_module/filter.py                               │
│                                                                  │
│  [ ] 3.1 Create filter.py with auto_filter_clips()              │
│  [ ] 3.2 Implement composite scoring                             │
│  [ ] 3.3 Implement rejection rules                               │
│  [ ] 3.4 Integrate into /api/video/analyze pipeline              │
│                                                                  │
│  PHASE 4: ENHANCED UI (3-4 hours)                                │
│  ─────────────────────────────────────                           │
│  Files: index.html                                               │
│                                                                  │
│  [ ] 4.1 Score visualization (color-coded bars per clip)        │
│  [ ] 4.2 Reject/Keep toggle display                              │
│  [ ] 4.3 Story structure timeline view                           │
│  [ ] 4.4 Filter log display                                      │
│  [ ] 4.5 Drag-to-reorder clips                                   │
│                                                                  │
│  PHASE 5: TEXT-DRIVEN RE-EDIT (3-4 hours)                        │
│  ─────────────────────────────────────                           │
│  Files: app.py, index.html                                       │
│                                                                  │
│  [ ] 5.1 Update /api/chat/script to understand edit commands    │
│  [ ] 5.2 Create /api/edit/reorder endpoint                      │
│  [ ] 5.3 Create /api/edit/trim endpoint                         │
│  [ ] 5.4 Frontend: natural language → JSON → FFmpeg             │
│                                                                  │
│  PHASE 6: POLISH + TESTING (2-3 hours)                           │
│  ─────────────────────────────────────                           │
│                                                                  │
│  [ ] 6.1 Fix clean_temp() bug                                    │
│  [ ] 6.2 Fix seekTo() sync issues                                │
│  [ ] 6.3 Fix getGlobalTime() mapping                             │
│  [ ] 6.4 Test with multiple video combinations                  │
│  [ ] 6.5 Token cost optimization                                 │
│                                                                  │
│  TOTAL: ~16-22 hours                                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## 9. NEW JSON SCHEMA

### Complete Output Schema (what Gemini returns in Stage 1):

```json
{
  "project_understanding": "A raw emotional video about job struggle — needs tight pacing, strong mirror hook, despair-to-hope arc. Instagram Reels demands instant grab.",
  "total_clips_found": 8,
  "clips_kept": 5,
  "clips_rejected": 3,
  "final_duration_estimate": "55s",
  "story_structure": [
    "HOOK: Mirror shot",
    "SETUP: Empty room wide",
    "CONFLICT: Phone scrolling montage",
    "CLIMAX: Phone throw + breakdown",
    "RESOLUTION: Bed determination",
    "LOOP: Mirror smile callback"
  ],
  "editor_notes": "Start aggressive with mirror hook — it's the strongest opener. Phone scrolling builds tension naturally. The breakdown moment at climax is the emotional peak — hold it slightly longer. End on hope — bed scene to mirror callback gives perfect loop for Instagram.",
  "alternative_approaches": [
    "Start with bed scene for mystery, then flashback to struggle",
    "Use only close-ups, no wide shots — more intimate feel"
  ],
  "clips": [
    {
      "id": 1,
      "source_file": "VID_20260615_102824.mp4",
      "start": "00:30",
      "end": "00:40",
      "description": "Subject looking into bathroom mirror, paper stuck on mirror reading 'Kab Lagegi JOB?' — direct eye contact with reflection, genuine frustration visible",
      
      "hook_score": 9,
      "emotional_intensity": 8,
      "shot_quality": 7,
      "story_fit": 9,
      "energy_level": 7,
      "uniqueness_score": 9,
      "transition_potential": 8,
      "composite_score": 7.95,
      
      "story_role": "HOOK",
      "keep": true,
      "reject_reason": null,
      "duplicate_of": null,
      
      "trim_to": {"start": "00:31", "end": "00:36"},
      "transition_in": "hard cut",
      "transition_out": "dip to black 0.3s",
      
      "caption_idea": "Kab Lagegi JOB? 💔",
      "sfx_suggestion": "deep bass hit + heartbeat at 'JOB' reveal",
      
      "shot_type": "close-up",
      "emotion": "frustration",
      "mood": "desperate",
      "camera_angle": "eye-level mirror reflection, subject looking at own reflection",
      "lighting": "harsh bathroom overhead, creating stark shadows",
      "color_palette": "cool white + skin tones, slightly desaturated",
      "sound_design": "silence before paper reveal, then bass drop"
    },
    {
      "id": 2,
      "source_file": "VID_20260615_102824.mp4",
      "start": "01:15",
      "end": "01:28",
      "description": "Top-down shot of subject lying on bed, scrolling phone — indeed/job apps visible on screen",
      
      "hook_score": 3,
      "emotional_intensity": 4,
      "shot_quality": 3,
      "story_fit": 6,
      "energy_level": 2,
      "uniqueness_score": 4,
      "transition_potential": 5,
      "composite_score": 4.15,
      
      "story_role": "B-ROLL",
      "keep": false,
      "reject_reason": "Top-down angle is visually weak — use the close-up phone scroll instead",
      "duplicate_of": null,
      
      "trim_to": {"start": "01:16", "end": "01:22"},
      "transition_in": "hard cut",
      "transition_out": "hard cut",
      
      "caption_idea": null,
      "sfx_suggestion": "phone tap sounds + notification pings",
      
      "shot_type": "top-down",
      "emotion": "numbness",
      "mood": "defeated",
      "camera_angle": "overhead top-down — flat, unemotional perspective",
      "lighting": "dim room light, phone screen glow on face",
      "color_palette": "dark blues + phone screen blue-white",
      "sound_design": "ambient room tone + phone UI sounds"
    },
    {
      "id": 3,
      "source_file": "VID_20260615_102824.mp4",
      "start": "00:55",
      "end": "01:10",
      "description": "Close-up of phone screen — job rejection emails piling up, thumb scrolling through 'Unfortunately...' messages",
      
      "hook_score": 7,
      "emotional_intensity": 9,
      "shot_quality": 6,
      "story_fit": 9,
      "energy_level": 6,
      "uniqueness_score": 8,
      "transition_potential": 7,
      "composite_score": 7.65,
      
      "story_role": "CONFLICT",
      "keep": true,
      "reject_reason": null,
      "duplicate_of": null,
      
      "trim_to": {"start": "00:56", "end": "01:03"},
      "transition_in": "fade in 0.3s",
      "transition_out": "hard cut",
      
      "caption_idea": "Unfortunately... 😞",
      "sfx_suggestion": "notification chimes → distorted/reversed → bass rumble",
      
      "shot_type": "extreme-close-up",
      "emotion": "despair",
      "mood": "hopeless",
      "camera_angle": "tight on phone screen, slight handheld shake",
      "lighting": "phone screen as only light source, face reflection visible on glass",
      "color_palette": "white email UI + blue phone glow",
      "sound_design": "typing sounds + email notification stacking up"
    }
  ]
}
```

---

## 10. FRONTEND CHANGES

### Current UI vs New UI:

```
CURRENT RIGHT PANEL:                  NEW RIGHT PANEL:
┌──────────────────────┐             ┌──────────────────────────┐
│ AI Responses          │             │ 🎯 Intent                │
│ [General] [Script]    │             │ ┌──────────────────────┐ │
│                       │             │ │ Emotional student    │ │
│ Mode: ○Suggest ○Auto │             │ │ video, unemployed    │ │
│ [✨ Analyze Video]    │             │ │ struggle, Instagram  │ │
│                       │             │ │ Reels, 60s duration  │ │
│ ┌───────────────────┐ │             │ └──────────────────────┘ │
│ │ Chat history      │ │             │ [✏️ Edit] [🎬 Generate] │
│ │                   │ │             │                          │
│ │                   │ │             │ 📊 Analysis Results      │
│ │                   │ │             │ ┌──────────────────────┐ │
│ └───────────────────┘ │             │ │ ✅ 5 kept · ❌ 3 rej  │ │
│                       │             │ │ ⏱️ 55s / 60s target  │ │
│ [Ask AI…        ➔]   │             │ └──────────────────────┘ │
└──────────────────────┘             │                          │
                                     │ 📋 Story Structure        │
                                     │ HOOK → SETUP → CONFLICT  │
                                     │ → CLIMAX → RESOLUTION    │
                                     │                          │
                                     │ 🎬 Clips (expandable)    │
                                     │ #1 ⛳ HOOK score 7.95    │
                                     │ #3 🔥 CONFLICT score 7.65│
                                     │ #5 💪 CLIMAX score 8.10  │
                                     │ ──────────────────────── │
                                     │ #2 ❌ REJECTED (top-down)│
                                     │ #4 ❌ DUPLICATE of #1    │
                                     │                          │
                                     │ [✨ Re-Analyze]          │
                                     │ [📤 Export Final]        │
                                     │                          │
                                     │ 💬 [Ask AI…        ➔]   │
└──────────────────────────────────────┘
```

### New Frontend Components Needed:

```javascript
// NEW STATE FIELDS
S.userIntent = {
    content_type: 'emotional',
    platform: 'instagram', 
    duration_target: 60,
    emotional_arc: 'despair→hope→determination',
    hook_requirement: 'Strong hook in first 3 seconds',
    music_vibe: 'cinematic orchestral',
    pacing: 'fast',
    raw_text: 'Emotional student video about unemployed struggle...'
};

S.script = null;              // Generated script
S.analysisResult = null;      // Full Stage 1 result  
S.filteredClips = null;       // Stage 2 filtered + sorted
S.filterLog = [];             // Stage 2 log messages
S.selectedClips = {};         // User can override keep/reject

// NEW UI SECTIONS TO BUILD
// 1. IntentCapture — collapsible textarea/form
// 2. ScriptDisplay — shows generated script structure
// 3. ScoreVisualization — 7-dimension score bars per clip
// 4. StoryStructureTimeline — HOOK→SETUP→... visual flow
// 5. ClipCard — expandable card per clip with all scores
// 6. RejectList — collapsible list of rejected clips with reasons
// 7. FilterLog — expandable log of auto-filter decisions
```

---

## 11. BACKEND CHANGES

### Files to Create:

| File | Purpose |
|------|---------|
| `video_module/filter.py` | Auto-filter + composite scoring |
| `video_module/script_generator.py` | Script generation from intent |
| `video_module/prompts.py` | All dynamic prompt builders |

### Files to Modify:

| File | Changes |
|------|---------|
| `app.py` | New endpoints: `/api/intent/analyze`, `/api/script/generate`, `/api/edit/*` |
| `video_module/analyzer.py` | Replace static prompt with `build_smart_analysis_prompt()` |
| `video_module/sequencer.py` | Replace with story_role ordering |
| `video_module/assembler.py` | Fix `clean_temp()`, add transition support |
| `index.html` | Add intent UI, score display, story structure view |

### New API Endpoints:

```python
# app.py — NEW ENDPOINTS

@app.post("/api/intent/analyze")
async def analyze_with_intent(data: dict):
    """
    NEW: Full pipeline with user intent.
    Body: {
        "video_paths": [...],
        "user_intent": {
            "content_type": "emotional",
            "platform": "instagram",
            "duration_target": 60,
            "emotional_arc": "despair→hope→determination",
            ...
        },
        "mode": "suggest" | "auto"
    }
    Returns: Full Stage 1-2-3 results
    """
    # Stage 1: Smart analysis with intent
    # Stage 2: Auto-filter
    # Stage 3: FFmpeg assembly (if auto)


@app.post("/api/script/generate")
async def generate_script(data: dict):
    """
    Generate script from user intent (before clips).
    Body: { "user_intent": {...} }
    Returns: Generated script JSON
    """


@app.post("/api/edit/reorder")
async def reorder_clips(data: dict):
    """
    Text-driven reorder.
    Body: { "clips": [...], "new_order": [3,1,2], "video_paths": [...] }
    Returns: Updated clips + FFmpeg path
    """


@app.post("/api/edit/trim")
async def trim_clip(data: dict):
    """
    Text-driven trim update.
    Body: { "clip_id": 1, "new_trim": {"start":"00:05","end":"00:10"}, ... }
    Returns: Updated clip + re-assembled video
    """
```

---

## 12. COMPLETE EXAMPLE

### End-to-End: 2 Raw Clips → Final Instagram Reel

```
╔══════════════════════════════════════════════════════════════════╗
║              COMPLETE EXAMPLE WALKTHROUGH                        ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  INPUT: 2 raw video files                                        ║
║  ┌─────────────────────┐  ┌─────────────────────┐              ║
║  │ VID_1.mp4 (2:30)    │  │ VID_2.mp4 (1:45)    │              ║
║  │                     │  │                     │              ║
║  │ 00:00-00:30 Setup   │  │ 00:00-00:25 Walking │              ║
║  │ 00:30-00:40 Mirror  │  │ 00:25-00:50 Table   │              ║
║  │ 00:40-00:55 Walking │  │ 00:50-01:10 Laptop  │              ║
║  │ 00:55-01:10 Phone   │  │ 01:10-01:30 Window  │              ║
║  │ 01:10-01:30 Bed     │  │ 01:30-01:45 Door    │              ║
║  │ 01:30-02:30 Extra   │  │                     │              ║
║  └─────────────────────┘  └─────────────────────┘              ║
║                                                                  ║
║  ─────────────────────────────────────────────────────────────  ║
║                                                                  ║
║  STAGE 0: USER INTENT                                            ║
║  ┌──────────────────────────────────────────────────────────┐  ║
║  │ "Emotional student video about unemployed struggle.       │  ║
║  │  Instagram Reels. 60 seconds. Strong hook first 3 sec.    │  ║
║  │  Arc: despair → hope → determination. Keep it real."      │  ║
║  └──────────────────────────────────────────────────────────┘  ║
║                                                                  ║
║  ─────────────────────────────────────────────────────────────  ║
║                                                                  ║
║  STAGE 1: SMART ANALYSIS (Gemini call, ~25s, ~30k tokens)        ║
║  ┌──────────────────────────────────────────────────────────┐  ║
║  │ Gemini watches BOTH videos WITH user intent context.      │  ║
║  │                                                           │  ║
║  │ Detects 8 total scenes across both videos:                │  ║
║  │                                                           │  ║
║  │  #1 Mirror shot (VID_1, 00:30-00:40)                     │  ║
║  │     hook=9, emotion=8, story_fit=9 → HOOK ✅              │  ║
║  │                                                           │  ║
║  │  #2 Empty room (VID_1, 00:00-00:30)                      │  ║
║  │     hook=5, emotion=4, story_fit=7 → SETUP ✅             │  ║
║  │                                                           │  ║
║  │  #3 Phone scroll rejections (VID_1, 00:55-01:10)         │  ║
║  │     hook=7, emotion=9, story_fit=9 → CONFLICT ✅          │  ║
║  │                                                           │  ║
║  │  #4 Walking hallway (VID_1, 00:40-00:55)                  │  ║
║  │     hook=2, emotion=3, story_fit=4 → REJECT ❌            │  ║
║  │     reject_reason: "low energy filler, doesn't advance    │  ║
║  │                     the despair→hope narrative"           │  ║
║  │                                                           │  ║
║  │  #5 Laptop frustration (VID_2, 00:50-01:10)              │  ║
║  │     hook=6, emotion=8, story_fit=8 → CLIMAX ✅            │  ║
║  │                                                           │  ║
║  │  #6 Bed calm/determination (VID_1, 01:10-01:30)          │  ║
║  │     hook=4, emotion=7, story_fit=8 → RESOLUTION ✅        │  ║
║  │                                                           │  ║
║  │  #7 Top-down table (VID_2, 00:25-00:50)                   │  ║
║  │     hook=3, emotion=2, shot_quality=3 → REJECT ❌         │  ║
║  │     reject_reason: "top-down is visually flat;            │  ║
║  │                     content doesn't serve emotional arc"  │  ║
║  │                                                           │  ║
║  │  #8 Door exit/new start (VID_2, 01:30-01:45)             │  ║
║  │     hook=5, emotion=6, story_fit=7 → LOOP ✅              │  ║
║  │     duplicate_of: null (unique ending callback)           │  ║
║  └──────────────────────────────────────────────────────────┘  ║
║                                                                  ║
║  ─────────────────────────────────────────────────────────────  ║
║                                                                  ║
║  STAGE 2: AUTO FILTER (Python, zero tokens)                       ║
║  ┌──────────────────────────────────────────────────────────┐  ║
║  │                                                           │  ║
║  │  ✅ #1 Mirror  → HOOK       (score 7.95, dur 5s)          │  ║
║  │  ✅ #2 Room    → SETUP      (score 6.15, dur 8s)          │  ║
║  │  ✅ #3 Phone   → CONFLICT   (score 7.65, dur 7s)          │  ║
║  │  ✅ #5 Laptop  → CLIMAX     (score 7.10, dur 10s)         │  ║
║  │  ✅ #6 Bed     → RESOLUTION (score 6.80, dur 8s)          │  ║
║  │  ✅ #8 Door    → LOOP       (score 6.25, dur 6s)          │  ║
║  │                                                           │  ║
║  │  ❌ #4 Walking → REJECT (low energy, story_fit < 5)       │  ║
║  │  ❌ #7 Table   → REJECT (top-down, flat shot_quality)     │  ║
║  │                                                           │  ║
║  │  Total kept duration: 44 seconds                          │  ║
║  │  Target: 60 seconds → ROOM for text overlays + pacing     │  ║
║  │                                                           │  ║
║  │  Story order: HOOK → SETUP → CONFLICT → CLIMAX →          │  ║
║  │               RESOLUTION → LOOP                           │  ║
║  └──────────────────────────────────────────────────────────┘  ║
║                                                                  ║
║  ─────────────────────────────────────────────────────────────  ║
║                                                                  ║
║  STAGE 3: FFmpeg EXECUTION                                       ║
║  ┌──────────────────────────────────────────────────────────┐  ║
║  │                                                           │  ║
║  │  clip_001.mp4 ← VID_1 trimmed 00:31→00:36 (Mirror HOOK)  │  ║
║  │  clip_002.mp4 ← VID_1 trimmed 00:04→00:12 (Room SETUP)   │  ║
║  │  clip_003.mp4 ← VID_1 trimmed 00:56→01:03 (Phone CONFL)  │  ║
║  │  clip_004.mp4 ← VID_2 trimmed 00:52→01:02 (Laptop CLIM)  │  ║
║  │  clip_005.mp4 ← VID_1 trimmed 01:12→01:20 (Bed RESOL)    │  ║
║  │  clip_006.mp4 ← VID_2 trimmed 01:31→01:37 (Door LOOP)    │  ║
║  │                                                           │  ║
║  │  CONCAT → final_1686942000.mp4 (44 seconds)               │  ║
║  └──────────────────────────────────────────────────────────┘  ║
║                                                                  ║
║  ─────────────────────────────────────────────────────────────  ║
║                                                                  ║
║  STAGE 4: TEXT EDIT (optional)                                    ║
║  ┌──────────────────────────────────────────────────────────┐  ║
║  │                                                           │  ║
║  │  User: "Bed scene pehle lao, laptop ke baad mirror        │  ║
║  │         callback karo"                                    │  ║
║  │                                                           │  ║
║  │  Python: reorder JSON → FFmpeg re-run                     │  ║
║  │  New order: HOOK→SETUP→CONFLICT→RESOLUTION→CLIMAX→LOOP   │  ║
║  │                                                           │  ║
║  │  🎯 ZERO Gemini tokens used!                              │  ║
║  └──────────────────────────────────────────────────────────┘  ║
║                                                                  ║
║  FINAL OUTPUT: 44-second cinematic Instagram Reel                 ║
║  ┌──────────────────────────────────────────────────────────┐  ║
║  │ 00:00-00:05 ⛳ HOOK: Mirror "Kab Lagegi JOB?"             │  ║
║  │ 00:05-00:13 🏠 SETUP: Empty room, morning light           │  ║
║  │ 00:13-00:20 💔 CONFLICT: "Unfortunately..." emails        │  ║
║  │ 00:20-00:28 🛏️ RESOLUTION: Bed, calm, determined         │  ║
║  │ 00:28-00:38 💻 CLIMAX: Laptop slam, frustration peak     │  ║
║  │ 00:38-00:44 🔄 LOOP: Door opens, sunlight floods in      │  ║
║  └──────────────────────────────────────────────────────────┘  ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

---

## 13. FILE CHANGES SUMMARY

### Files to CREATE:

```
video_module/filter.py          — Auto-filter + composite scoring
video_module/script_generator.py— Script from intent
video_module/prompts.py         — All dynamic prompt builders
```

### Files to MODIFY:

```
app.py                          — New endpoints, updated pipeline
video_module/analyzer.py        — Dynamic prompt, new schema validation
video_module/sequencer.py       — Story role ordering
video_module/assembler.py       — Fix clean_temp, add transitions
config.py                       — Add filter thresholds
index.html                      — Intent UI, scores, story view
```

### Files to KEEP (no changes):

```
video_module/uploader.py        — Works fine
video_module/__init__.py        — Package init
audio_module/*                  — All audio modules work
chroma_module/db.py             — ChromaDB works
requirements.txt                — Same dependencies
.env                           — Same config
```

---

## 14. YOUTUBE CONTENT

### Video Titles (from your research):

1. **"Maine AI Ko 2 Raw Clips Diye — Usne Khud Script Likhi, Best Moments Chune, Final Video Banaya 🤯"**
2. **"Jo 3 Second Viewer Ko Rokta Hai — AI Woh Moment Khud Dhundh Sakta Hai? | Live Experiment"**
3. **"Meri Video Bekar Kyun Lagi? AI Ne Bataya — Aur Khud Fix Bhi Kar Diya 😳 | HyperEdit AI"**

### Thumbnail Design:

```
┌─────────────────────────────────────────────────────────────┐
│  LEFT SIDE              CENTER          RIGHT SIDE          │
│  ┌──────────────┐         🧠            ┌──────────────┐   │
│  │              │         ⚡            │              │   │
│  │  RAW FOOTAGE │         │            │  AI EDITED ✓ │   │
│  │  2 messy     │    ─────┼─────▶      │  7 clean     │   │
│  │  clips       │         │            │  color-coded │   │
│  │  timecode    │         │            │  cuts        │   │
│  │  visible     │         │            │  energy      │   │
│  │              │         │            │  curve       │   │
│  └──────────────┘         │            └──────────────┘   │
│                           │                                │
│  ┌─────────────────────────────────────────────────────┐  │
│  │  Hook: 9/10 🔥 | Emotion: Tension ✅ | Dur: 57s ✅  │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                             │
│  Background: Dark #0c0c21, high contrast, no face needed    │
└─────────────────────────────────────────────────────────────┘
```

### Video Script Structure (from your research):

```
[0:00-0:20]  HOOK — "Maine AI ko sirf 2 raw clips diye..."
             Show the HOOK moment (mirror shot)
             Reveal AI chose it because hook_score = 9/10

[0:20-1:30] PROBLEM — Current generic output vs what's needed
             Show old output: "high-angle tension" (useless)
             Explain: AI ko context nahi diya tha
             "AI doctor hai — bimari batao to ilaaj karega"

[1:30-5:00] SOLUTION — Live build
             Show user intent flow (50 words → context)
             Show new JSON output with scores
             Show auto-filter rejecting bad clips
             Show FFmpeg assembly

[5:00-5:30] CTA — GitHub link, like, subscribe
             Next video teaser: beat sync + color mood
```

---

## 📊 FINAL SCORECARD

| Metric | Current | After Implementation |
|--------|---------|---------------------|
| **Context Awareness** | 0% | 100% |
| **Auto Decision Making** | 0% | 90% |
| **Clip Rejection** | Manual | Automatic |
| **Story Structure** | None | HOOK→SETUP→...→LOOP |
| **Scoring Dimensions** | 3/7 | 7/7 |
| **Text-Driven Editing** | Partial | Full |
| **Token Efficiency** | Per-clip | One-time 30k |
| **Output Quality** | Generic | Context-specific |
| **YouTube-Ready** | 40% | 95% |

---

> **Generated:** 2026-06-16  
> **Project:** `C:/Users/HELLO/Videos/sounds/web`  
> **Files:** This + `DEEP_ANALYSIS.md` = complete project documentation
