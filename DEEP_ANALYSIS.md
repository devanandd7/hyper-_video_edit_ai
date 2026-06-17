# 🎬 HyperEdit AI — Deep Architecture & Flow Analysis

> **Date:** 2026-06-16  
> **Version:** 2.1.0  
> **Stack:** FastAPI + Gemini AI + FFmpeg + ChromaDB + Vanilla JS UI

---

## 📑 Table of Contents

1. [Overall Architecture](#1-overall-architecture)
2. [Complete Flow (Step-by-Step)](#2-complete-flow-step-by-step)
3. [Module-by-Module Breakdown](#3-module-by-module-breakdown)
4. [AI Kaise Kaam Karta Hai (How AI Works)](#4-ai-kaise-kaam-karta-hai)
5. [Clip Marking System](#5-clip-marking-system)
6. [Video Sync Problem Analysis](#6-video-sync-problem-analysis)
7. [Clip Editing Process (FFmpeg)](#7-clip-editing-process-ffmpeg)
8. [Model & Prompt Architecture](#8-model--prompt-architecture)
9. [Bugs, Issues & Problems Found](#9-bugs-issues--problems-found)
10. [Comparison: Current vs Ideal Flow](#10-comparison-current-vs-ideal-flow)
11. [Recommendations](#11-recommendations)

---

## 1. Overall Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     HYPEREDIT AI SYSTEM                          │
├─────────────────────────────────────────────────────────────────┤
│  FRONTEND (index.html)          BACKEND (app.py FastAPI)         │
│  ┌──────────────────┐          ┌────────────────────────┐       │
│  │ Video Upload UI  │──POST──▶│ /api/video/upload       │       │
│  │ Audio Upload UI  │──POST──▶│ /api/audio/upload       │       │
│  │ Timeline Editor  │         │ /api/video/analyze ◀──▶│       │
│  │ AI Chat Panel    │──POST──▶│ /api/chat/general       │       │
│  │  (General/Script)│──POST──▶│ /api/chat/script        │       │
│  │ Settings Modal   │──POST──▶│ /api/config             │       │
│  └──────────────────┘          └───────────┬────────────┘       │
│                                             │                    │
│                    ┌────────────────────────┼────────────┐       │
│                    │     PYTHON MODULES     │            │       │
│                    │  ┌─────────────────────▼──────────┐ │       │
│                    │  │ video_module/                  │ │       │
│                    │  │  uploader.py  → Gemini upload  │ │       │
│                    │  │  analyzer.py  → Gemini prompt  │ │       │
│                    │  │  sequencer.py → Clip ordering  │ │       │
│                    │  │  assembler.py → FFmpeg output  │ │       │
│                    │  └────────────────────────────────┘ │       │
│                    │  ┌────────────────────────────────┐ │       │
│                    │  │ audio_module/                  │ │       │
│                    │  │  seeder.py   → Gemini + Chroma │ │       │
│                    │  │  searcher.py → ChromaDB query  │ │       │
│                    │  │  tagger.py   → Gemini audio    │ │       │
│                    │  └────────────────────────────────┘ │       │
│                    │  ┌────────────────────────────────┐ │       │
│                    │  │ chroma_module/                 │ │       │
│                    │  │  db.py → PersistentClient      │ │       │
│                    │  └────────────────────────────────┘ │       │
│                    └────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

### Tech Stack Summary

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Backend Server** | FastAPI + Uvicorn | REST API server, auto-reload |
| **AI Engine** | Google Gemini (via `google-genai`) | Video analysis, audio tagging, chat |
| **Model** | `gemini-3.5-flash` (configurable) | All AI tasks (single model) |
| **Video Processing** | FFmpeg (subprocess) | Cut, concat, compress, thumbnail |
| **Vector DB** | ChromaDB + SentenceTransformer | Audio segment similarity search |
| **Frontend** | Vanilla JS + Tailwind CSS | Full SPA video editor UI |
| **Config** | `.env` file + `config.py` | API keys, paths, compression settings |

---

## 2. Complete Flow (Step-by-Step)

### 🔵 FLOW A: User Uploads Video → AI Analysis → Output

```
Step 1: User clicks "Import Media" or drags video
    ↓
Step 2: Frontend uploads via POST /api/video/upload
    ├── Saves to temp/upload_<timestamp>_<filename>
    ├── Extracts duration via ffprobe
    ├── Extracts thumbnail at 00:01 via ffmpeg
    └── Returns {name, path, duration_sec, thumbnail_b64}
    
Step 3: User adds video to timeline (click + button)
    ├── S.timelineClips.push(video)
    ├── S.totalDur = sum of all clip durations
    └── updateTimeline() renders ruler + tracks

Step 4: User clicks "✨ Analyze Video"
    ├── Frontend sends POST /api/video/analyze
    │   body: { video_paths: [...], mode: 'suggest'|'auto' }
    │
    ├── BACKEND PROCESSING:
    │
    │   [A] For EACH video path (per-clip queue):
    │   │
    │   │   4a. upload_video(vp) 
    │   │       ├── compress_video() if > 15MB
    │   │       │   ├── FFmpeg: scale to 720x480, 24fps, CRF=28
    │   │       │   └── Returns compressed path
    │   │       ├── client.files.upload(file=upload_path)
    │   │       ├── Poll until state == "ACTIVE" (max 180s)
    │   │       └── Returns (video_file, upload_path)
    │   │
    │   │   4b. analyze_video(video_file)
    │   │       ├── Gemini prompt with ANALYSIS_PROMPT + video_file
    │   │       ├── response_mime_type="application/json"
    │   │       ├── Extract JSON from response
    │   │       ├── Normalize clip fields
    │   │       ├── Validate against Schema
    │   │       ├── Retry up to MAX_RETRY (3) times
    │   │       └── Returns analysis dict with clips[]
    │   │
    │   │   4c. Adjust clip IDs (globally unique)
    │   │
    │   └── [End per-clip loop]
    │
    │   [B] MERGE all per-clip analyses into one
    │       ├── Combine clips[], issues[], recommended_order
    │       └── Average sequence_score
    │
    │   [C] extract_clip_sequence(combined_analysis)
    │       ├── Reorder clips by recommended_order
    │       ├── Set use_start/use_end from best_segment
    │       └── Returns sequenced_clips
    │
    │   [D] Audio Matching (if ChromaDB has data)
    │       └── For each clip: search_audio_for_scene()
    │           └── ChromaDB.query(query_texts=[desc+mood+scene_type])
    │
    │   [E] Auto-Assemble (if mode=='auto')
    │       ├── Concat all video paths via FFmpeg
    │       ├── assemble_video(concat_path, sequenced_clips)
    │       │   ├── Pass 1: Cut each clip by best_segment times
    │       │   └── Pass 2: Concat all cut clips into final video
    │       └── Returns final_video_path
    │
    └── Returns { success, analysis, sequenced, audio_results, final_video }

Step 5: Frontend receives response
    ├── S.results['timeline'] = response
    ├── updatePlayer() → loads final_video or clip sequence
    ├── updateTimeline() → renders sequenced clips on tracks
    └── Chat shows analysis details (cinematic breakdown)
```

### 🔵 FLOW B: Audio Library Seeding

```
Step 1: User puts .mp3/.wav files in audio_library/
    ↓
Step 2: User clicks "🌱 Seed to Database" 
    │  OR runs: python main.py seed-audio
    ↓
Step 3: seed_audio_library()
    ├── List all audio files in audio_library/
    ├── For each file:
    │   ├── Check if already seeded (skip if exists)
    │   ├── tag_audio_file(audio_path)
    │   │   ├── client.files.upload(file=audio_path)
    │   │   ├── Wait for ACTIVE state
    │   │   ├── Gemini analyze with AUDIO_TAG_PROMPT
    │   │   ├── Returns {segments: [{label, start_sec, end_sec, ...}]}
    │   │   └── client.files.delete() (cleanup quota)
    │   └── For each segment:
    │       └── ChromaDB.add(id="filename__label", document=desc+scene_types)
    └── Print summary
```

### 🔵 FLOW C: AI Chat (Script Mode)

```
Step 1: User switches to "Script" mode in chat
    ↓
Step 2: User types: "analyze and trim clip 2 to 5 seconds"
    ↓
Step 3: POST /api/chat/script
    ├── Gemini system prompt: return JSON {reply, commands[]}
    ├── Command types: analyze, seek, trim, reorder, message
    ├── Parses Gemini JSON response
    └── Returns {reply, commands}
    ↓
Step 4: Frontend renders command buttons
    ├── User clicks "Run" on each command
    └── executeCommand() performs action
```

---

## 3. Module-by-Module Breakdown

### 3.1 `app.py` — FastAPI Backend (Main Server)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Serve index.html (SPA) |
| `/api/config` | GET/POST | Read/write API key + model |
| `/api/db/status` | GET | ChromaDB count + status |
| `/api/audio/list` | GET | List audio_library files |
| `/api/audio/upload` | POST | Upload audio files |
| `/api/audio/seed` | POST | Start background seeding |
| `/api/audio/file/{name}` | GET | Stream audio file |
| `/api/video/upload` | POST | Upload video + thumb + duration |
| `/api/video/stream` | GET | Stream video by path |
| `/api/video/analyze` | POST | **Main pipeline** — full analysis |
| `/api/video/cleanup` | DELETE | Delete temp uploads |
| `/api/chat/general` | POST | Rule-based/Gemini casual chat |
| `/api/chat/script` | POST | Gemini structured command chat |

**Key Design Decisions:**
- Per-clip queue system (analyzes each video separately to avoid timeout)
- Merge step combines all per-clip results
- Auto-assembly only in `auto` mode
- Audio matching is non-blocking (wrapped in try/except)

### 3.2 `video_module/uploader.py` — Gemini File Upload

```
compress_video() → FFmpeg: 720p, 24fps, CRF=28, mono audio
    ├── Skip if file < 15MB
    ├── Skip if compression ratio < 0.35
    └── Skip if no meaningful size reduction

upload_video() → client.files.upload()
    ├── Timeout: 90s for upload
    ├── Polling: every 2s, max 180s for processing
    └── Error handling: 403 permission, timeout
```

**⚠️ Problem:** Uses thread-based timeout with `ThreadPoolExecutor` — this can be flaky. The `future.result(timeout=...)` may not properly kill the underlying request on timeout.

### 3.3 `video_module/analyzer.py` — Gemini Video Analysis

```
ANALYSIS_PROMPT (full cinematographer prompt)
    ↓
Gemini: model=GEMINI_MODEL, response_mime_type="application/json"
    ↓
_extract_json_object() — robust JSON extraction from response
    ↓
_normalize_clip_fields() — fix best_segment formats
    ↓
_validate_analysis_json() — strict schema validation
    ↓
Retry loop: MAX_RETRY=3 attempts
    ↓
Timeout: VIDEO_ANALYSIS_TIMEOUT=300s
```

**Prompt Output Schema (what Gemini returns):**
```json
{
  "total_clips": N,
  "clips": [
    {
      "id": 1,
      "start": "MM:SS", "end": "MM:SS",
      "shot_type": "close-up|wide|...",
      "camera_angle": "description",
      "emotion": "joy|tension|...",
      "view": "first-person POV|...",
      "background": "description",
      "focus": "depth-of-field analysis",
      "composition": "rule of thirds|...",
      "lighting": "golden hour|...",
      "color_palette": "teal-orange|...",
      "energy_level": "very-low|low|medium|high|peak",
      "scene_type": "establishing|action|dialogue|...",
      "mood": "single word",
      "hook_potential": 1-10,
      "flag_priority": 1|2|3,
      "best_segment": {"start":"MM:SS", "end":"MM:SS"},
      "description": "2-3 sentence cinematic description",
      "sound_design": "suggested SFX",
      "transition_suggestion": "how to transition"
    }
  ],
  "current_sequence_score": 1-10,
  "sequence_issues": ["issue 1", "issue 2"],
  "recommended_order": [2, 1, 3, 5, 4],
  "recommended_order_reasoning": "3-4 sentences why"
}
```

### 3.4 `video_module/sequencer.py` — Clip Ordering

Simple logic, no AI:
1. Take `recommended_order` from analysis
2. Look up each clip by ID
3. Set `use_start`/`use_end` from `best_segment` (fallback to full clip)
4. Return ordered clip array

### 3.5 `video_module/assembler.py` — FFmpeg Video Assembly

```
assemble_video(input_video, sequenced_clips)
    │
    ├── Pass 1: cut_clip() for each sequenced clip
    │   ├── ffmpeg -ss START -to END -i input -c:v libx264 -c:a aac output
    │   └── Output: temp/clip_001.mp4, temp/clip_002.mp4, ...
    │
    ├── Pass 2: concat_clips() 
    │   ├── Create concat list file
    │   └── ffmpeg -f concat -i list.txt -c:v libx264 -c:a aac output
    │
    └── clean_temp() — delete all temp files
```

**Additional functions:**
- `create_best_segment_preview()` — Extract best segment with "BEST PART" overlay
- `mark_best_segment_on_video()` — Mark START/END flags on full video

### 3.6 `audio_module/tagger.py` — Audio Analysis

```
tag_audio_file(audio_path)
    ├── client.files.upload(file=audio_path)
    ├── Wait for ACTIVE
    ├── Gemini: AUDIO_TAG_PROMPT + audio_file
    ├── Returns: {segments: [{label, start_sec, end_sec, ...}]}
    └── client.files.delete() — cleanup quota
```

### 3.7 `audio_module/seeder.py` — Batch Audio Seeding

```
seed_audio_library()
    ├── List all audio files
    ├── Skip already-seeded files
    ├── For each file: tag_audio_file()
    └── For each segment: ChromaDB.add()
```

### 3.8 `audio_module/searcher.py` — Audio Matching

```
search_audio_for_scene(clip_description, mood, scene_type)
    ├── Build query: description + mood + scene_type
    ├── ChromaDB.query(query_texts=[query], n_results=N)
    └── Returns [{filename, segment_label, start_sec, end_sec, match_score}]
```

**IMPORTANT:** No Gemini used here — pure ChromaDB cosine similarity. The embedding model is `all-MiniLM-L6-v2` (SentenceTransformer).

### 3.9 `chroma_module/db.py` — Vector Database

```
get_chroma_collection()
    ├── PersistentClient(path="./chroma_store")
    ├── Embedding: SentenceTransformer("all-MiniLM-L6-v2")
    ├── get_or_create_collection("sound_effects")
    └── ID format: "filename__label"
```

### 3.10 Frontend (`index.html`) — Vanilla JS SPA

**State Management (Global `S` object):**
```javascript
S = {
    videos: [],          // uploaded videos
    timelineClips: [],   // clips on timeline
    selected: null,      // selected video name
    results: {},         // analysis results keyed by name
    editMode: 'suggest', // 'suggest' | 'auto'
    chatMode: 'general', // 'general' | 'script'
    analyzing: false,
    totalDur: 60,
    timelineBaseDur: 60, // original clip sum for stable widths
    zoom: 1.0,
    autoPlayAll: false,
    currentClipIndex: 0,
    _seekTarget: null,   // pending seek on clip
    _bestFlags: [],      // cached best-segment flags
}
```

**Key Frontend Features:**
- Timeline with 4 tracks: Ruler, Text (AI clips), Media (raw clips), Audio (SFX)
- Playhead that auto-scrolls
- Multi-clip seeking with `_seekTarget` mechanism
- Best-segment flag markers (⛳) on ruler
- Chat with General/Script mode toggle
- Auto-play-all toggle in settings

---

## 4. AI Kaise Kaam Karta Hai (How AI Works)

### The Core AI Pipeline:

```
┌──────────────────────────────────────────────────────────┐
│                    AI PIPELINE                            │
│                                                          │
│  [1] Video Upload to Gemini                              │
│      ├── Compress if > 15MB (720p, 24fps, CRF=28)       │
│      ├── Upload via Gemini File API                      │
│      └── Wait for ACTIVE state                           │
│                                                          │
│  [2] Gemini Video Analysis                               │
│      ├── Send: ANALYSIS_PROMPT + video file              │
│      ├── Model: gemini-3.5-flash                         │
│      ├── Config: response_mime_type="application/json"   │
│      ├── Timeout: 300 seconds                            │
│      ├── Retry: up to 3 times on failure                 │
│      └── Output: Full cinematic JSON analysis             │
│                                                          │
│  [3] JSON Validation & Normalization                     │
│      ├── Extract JSON from response (robust parser)      │
│      ├── Normalize clip fields (fix best_segment)        │
│      └── Validate against required schema                │
│                                                          │
│  [4] Clip Sequencing                                     │
│      ├── Reorder by recommended_order                    │
│      └── Set use_start/use_end timestamps                │
│                                                          │
│  [5] Audio Matching (ChromaDB)                           │
│      ├── Build query: clip description + mood + type     │
│      ├── ChromaDB cosine similarity search               │
│      └── Return top-N matching audio segments            │
│                                                          │
│  [6] Auto Assembly (optional)                            │
│      ├── Concat all videos into one                      │
│      ├── Cut each clip by best_segment timestamps        │
│      └── Concat cut clips into final video               │
└──────────────────────────────────────────────────────────┘
```

### Gemini Is Used For:

| Task | Prompt | File Input | Output |
|------|--------|-----------|--------|
| **Video Analysis** | `ANALYSIS_PROMPT` (cinematographer) | Video file | JSON with clips |
| **Audio Tagging** | `AUDIO_TAG_PROMPT` (sound designer) | Audio file | JSON with segments |
| **Script Chat** | System prompt + user instruction | None (text only) | JSON with commands |
| **General Chat** | System prompt + user message | None (text only) | Plain text |

### Where Gemini Is NOT Used:

- **ChromaDB audio search** — pure cosine similarity on embeddings
- **Clip sequencing** — pure logic (reorder by ID)
- **Video assembly** — pure FFmpeg commands
- **Video compression** — pure FFmpeg

---

## 5. Clip Marking System

### How Clips Are Marked & Displayed:

```
🎬 CLIP MARKING FLOW:

1. Gemini analyzes video → returns clips with timestamps & best_segment
   
2. sequencer.py extracts:
   ├── use_start = best_segment.start (or clip.start as fallback)
   └── use_end   = best_segment.end   (or clip.end as fallback)

3. Frontend renders on timeline:
   
   ┌─────────────────────────────────────────────────────┐
   │ RULER:  ⛳#1          ⛳#2        ⛳#3               │
   │         (flag at     (flag at    (flag at           │
   │         midpoint)    midpoint)   midpoint)           │
   │                                                     │
   │ TEXT:  [close-up ⛳]  [wide 🔹]  [action ⛳]         │
   │        (orange)      (green)     (orange)           │
   │                                                     │
   │ MEDIA: [  VID_001.mp4  ][  VID_002.mp4  ]           │
   │        (dotted pattern) (dotted pattern)             │
   │                                                     │
   │ AUDIO:          [sfx:gunshot]    [sfx:wind]          │
   │                 (dashed red)     (dashed red)        │
   └─────────────────────────────────────────────────────┘

4. Best-segment flags (_renderFlags):
   ├── Position: calculated from use_start/use_end midpoint
   ├── Icon: ⛳ emoji
   ├── Color: yellow (#f1c40f) for best_segment, purple (#6c5ce7) otherwise
   └── Label: clip ID number

5. Text track pill colors by flag_priority:
   ├── flag_priority=1 → ORANGE (#f39c12) — ⛳ MUST USE hero clip
   ├── flag_priority=2 → GREEN (#2ecc71)  — 🔹 good supporting clip
   └── flag_priority=3 → BLUE (#3498db)   — optional/drop
```

### Flag Priority System:
| Priority | Meaning | Visual |
|----------|---------|--------|
| **1** | MUST USE — Hero clip, high hook potential | 🟠 Orange pill + ⛳ flag |
| **2** | Good supporting clip | 🟢 Green pill + 🔹 flag |
| **3** | Optional / can drop | 🔵 Blue pill |

---

## 6. Video Sync Problem Analysis

### ⚠️ CRITICAL ISSUE: Clip Sync & Duration Mapping

The most complex part of this system is how the frontend maps between:
- **Original clip durations** (for timeline bar widths)
- **Actual video element durations** (browser's `<video>` duration)
- **AI-analyzed best_segment timestamps** (within each clip)
- **Sequenced/concatenated video timebase**

### The Current Sync Implementation:

```javascript
// FRONTEND SEEKING LOGIC:

function seekTo(s) {
    let accum = 0;
    for (let i = 0; i < S.timelineClips.length; i++) {
        const c = S.timelineClips[i];
        if (s >= accum && s < accum + c.duration_sec) {
            const localTime = s - accum;
            S._seekTarget = { clipIndex: i, localTime, accum, autoPlay: false };
            S.currentClipIndex = i;
            v.src = `${API}/api/video/stream?path=${c.path}`;
            return;
        }
        accum += c.duration_sec;
    }
}

// Every 150ms interval:
if(S._seekTarget && v.readyState >= 1) {
    const mappedLocal = (st.localTime / nominalDur) * realDur;
    v.currentTime = mappedLocal;
    if(st.autoPlay) v.play();
    S._seekTarget = null;
}
```

### Sync Issues Found:

| # | Issue | Severity | Description |
|---|-------|----------|-------------|
| **S1** | `getGlobalTime()` mapping | 🔴 HIGH | Maps `(ct / realDur) * nominalDur` — but `v.duration` may not be available when video hasn't loaded. Falls back to `nominalDur`, which can cause position jumps. |
| **S2** | `_seekTarget` race condition | 🟡 MED | The 150ms interval polls `v.readyState >= 1`. If the video loads faster than 150ms, there's a visible delay before the seek applies. |
| **S3** | Concatenated video timebase mismatch | 🟡 MED | When using `final_video`, `v.currentTime` is used directly. But if FFmpeg concat introduces small timing differences, the playhead position on the ruler can drift from actual playback. |
| **S4** | `onended` handler overwrites `onloadedmetadata` | 🔴 HIGH | Both `seekTo()` and `seekAndPlay()` set `v.onended`, but `seekTo()` also relies on `onloadedmetadata` being set. These can conflict. |
| **S5** | `v.onloadedmetadata` not set in `seekTo()` | 🔴 HIGH | `seekTo()` does NOT set `v.onloadedmetadata` — it relies on the 150ms interval's `_seekTarget` mechanism. But if the video element already had a previous `onloadedmetadata` handler from `playClipSequence()` or `updatePlayer()`, it may interfere. |
| **S6** | Timeline bars use `timelineBaseDur` but playhead uses `totalDur` | 🟡 MED | `timelineBaseDur` is set once (sum of original durations). After analysis, if `S.totalDur` changes (different from base), ruler and playhead positions can disagree. |
| **S7** | Audio track clips mapped by wrong index | 🟡 MED | Audio track uses `i+1` as key into `audio_results`, but the audio_results keys come from clip IDs which may not match the media track index. |

### Detailed Sync Bug Analysis:

**Bug S1 — `getGlobalTime()` fallback mapping:**
```javascript
// PROBLEMATIC CODE:
const ct = isFinite(v.currentTime) ? v.currentTime : 0;
const nominalDur = S.timelineClips[S.currentClipIndex].duration_sec;
const realDur = isFinite(v.duration) && v.duration > 0 ? v.duration : nominalDur;
const safeCt = (ct / realDur) * nominalDur;
return accum + Math.min(safeCt, nominalDur);
```
- When `v.duration` is NaN or 0 (video just loaded), `realDur = nominalDur` → `safeCt = ct`
- But if actual video was compressed and has slightly different duration, then when `v.duration` becomes available, `safeCt` changes → **playhead jumps**

**Bug S4/S5 — `onended` + `onloadedmetadata` conflict:**
```javascript
// seekTo() sets:
v.onended = () => { /* auto-play next clip if S.autoPlayAll */ };

// But seekTo() does NOT set v.onloadedmetadata.
// The 150ms interval handles the seek via _seekTarget.
// However, if v already has an onloadedmetadata from a previous
// call to playClipSequence() → that handler fires first → may reset currentTime to 0!
```

### Current Workarounds (In Place):

1. **`_seekTarget` pattern** — defers the actual `v.currentTime = X` until video metadata is ready
2. **`timelineBaseDur`** — locks bar widths to original clip sum, preventing visual drift
3. **`nominalDur/realDur` mapping** — attempts to normalize different duration scales

### Is Sync Correct?

| Scenario | Status | Notes |
|----------|--------|-------|
| Single video, no analysis | ✅ Works | Simple seeking to clip start |
| Multiple clips, no analysis | ⚠️ Mostly works | Can glitch on rapid seeking |
| Multiple clips, AFTER analysis (final_video) | ✅ Works | Single video, simple seeking |
| Best-segment seeking after analysis | ⚠️ Flaky | The 150ms delay is noticeable |
| Auto-play-all sequence | ⚠️ Flaky | `onended` handlers can conflict |
| Rapid timeline clicking | ❌ Bad | `_seekTarget` may be overwritten before applied |

---

## 7. Clip Editing Process (FFmpeg)

### How Clips Are Cut & Assembled:

```
INPUT: Multiple video files + AI analysis with best_segment timestamps

PIPELINE:
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│  [1] CONCAT ALL VIDEOS (if multiple input files)                 │
│      ffmpeg -f concat -i list.txt -c copy concat.mp4             │
│      (fallback: re-encode if copy fails)                         │
│                                                                  │
│  [2] CUT EACH CLIP (Pass 1)                                      │
│      For each clip in sequenced_clips:                           │
│      ┌─────────────────────────────────────────────────────┐    │
│      │ ffmpeg -y -i concat.mp4                              │    │
│      │   -ss 00:01:05    (use_start from best_segment)     │    │
│      │   -to 00:01:12    (use_end from best_segment)       │    │
│      │   -c:v libx264 -preset ultrafast                    │    │
│      │   -c:a aac                                          │    │
│      │   temp/clip_001.mp4                                  │    │
│      └─────────────────────────────────────────────────────┘    │
│                                                                  │
│  [3] CONCAT CUT CLIPS (Pass 2)                                   │
│      Create list: file 'temp/clip_001.mp4'                      │
│                    file 'temp/clip_002.mp4'                      │
│      ffmpeg -f concat -i list.txt -c:v libx264 -c:a aac         │
│             -preset fast output/final_TIMESTAMP.mp4              │
│                                                                  │
│  [4] CLEANUP                                                      │
│      rm -rf temp/                                                │
└─────────────────────────────────────────────────────────────────┘
```

### FFmpeg Commands Used:

| Operation | Command | Notes |
|-----------|---------|-------|
| **Compress** | `ffmpeg -i in -vf scale=720:480,fps=24 -c:v libx264 -crf 28 -c:a aac -b:a 64k -ac 1 -ar 22050 out` | Aggressive compression for Gemini upload |
| **Thumbnail** | `ffmpeg -ss 00:01 -i in -vframes 1 -vf scale=240:135 out.jpg` | 1 frame at 1 second |
| **Cut clip** | `ffmpeg -i in -ss START -to END -c:v libx264 -preset ultrafast -c:a aac out` | Seek before input for accuracy |
| **Concat (fast)** | `ffmpeg -f concat -safe 0 -i list.txt -c copy out` | No re-encode (may fail) |
| **Concat (safe)** | `ffmpeg -f concat -safe 0 -i list.txt -c:v libx264 -c:a aac out` | Re-encode fallback |
| **Mark video** | `ffmpeg -i in -vf drawtext=... out` | BEST PART + START/END overlays |
| **Duration** | `ffprobe -v error -show_entries format=duration` | Get video length |

### ⚠️ Assembler Issues:

| # | Issue | Severity | Description |
|---|-------|----------|-------------|
| **A1** | `-ss` placed BEFORE `-i` | 🟡 MED | Fast but less accurate seeking. `-ss` after `-i` is more precise. |
| **A2** | `clean_temp()` is destructive | 🔴 HIGH | `shutil.rmtree(TEMP_PATH)` deletes ALL temp files, including uploads that haven't been processed yet |
| **A3** | `ultrafast` preset | 🟢 LOW | Lower quality output — intentional for speed |
| **A4** | No audio crossfade | 🟡 MED | Clips are hard-cut — no transition effect between them |
| **A5** | Timestamp format assumption | 🟡 MED | `_timestamp_to_seconds` pads to `HH:MM:SS` but `-to` expects duration, not end timestamp. Using `-to` with absolute timestamp works because `-ss` is before `-i` |

### Bug A2 — Destructive Cleanup:

```python
def clean_temp():
    """temp/ folder ke saare files delete karo."""
    import shutil
    if os.path.exists(TEMP_PATH):
        shutil.rmtree(TEMP_PATH)   # ❌ DELETES EVERYTHING including upload_* files!
        os.makedirs(TEMP_PATH, exist_ok=True)
```

This is called at the end of `assemble_video()` — it wipes ALL temp files. If multiple users or requests are running, this can delete files still in use by other processes.

---

## 8. Model & Prompt Architecture

### Current Model Configuration:

| Setting | Value | Source |
|---------|-------|--------|
| **Model** | `gemini-3.5-flash` | `.env` → `GEMINI_MODEL` |
| **API Key** | Configured via Settings UI | `.env` → `GEMINI_API_KEY` |
| **Response Format** | `application/json` | `response_mime_type` config |
| **Max Retries** | 3 | `config.py` → `MAX_RETRY` |
| **Upload Timeout** | 90s | `config.py` → `VIDEO_UPLOAD_TIMEOUT` |
| **Analysis Timeout** | 300s | `config.py` → `VIDEO_ANALYSIS_TIMEOUT` |

### Prompt Architecture:

```
ANALYSIS_PROMPT (121 lines)
├── Role: "world-class cinematographer AND choreographer AI"
├── Task 1: Detect scene changes → numbered clips
├── Task 2: Per-clip cinematic analysis (18 fields)
│   ├── shot_type: 15 possible values
│   ├── camera_angle, emotion, view, background, focus
│   ├── composition, lighting, color_palette
│   ├── energy_level: 5 levels
│   ├── scene_type: 8 types
│   ├── mood, hook_potential (1-10), flag_priority (1-3)
│   ├── best_segment: 4-8 second exact timestamps
│   ├── description: 2-3 sentence director's notes
│   ├── sound_design: suggested SFX
│   └── transition_suggestion: how to transition
├── Task 3: Overall rating (score 1-10 + issues)
├── Task 4: Recommended sequence (reorder + reasoning)
└── Format: VALID JSON ONLY, no markdown
```

**Strengths:**
- Extremely detailed — gives Gemini everything it needs
- Structured output with constrained values (enums)
- Fallback handling for missing optional fields
- Robust JSON extraction from messy responses

**Weaknesses:**
- Very long prompt = more tokens = slower & costlier
- Forces ALL 18 fields per clip = larger responses
- No temperature control (uses Gemini defaults)
- Single prompt approach — no chain-of-thought or multi-step

---

## 9. Bugs, Issues & Problems Found

### 🔴 CRITICAL Issues:

| # | File | Issue | Impact |
|---|------|-------|--------|
| **C1** | `assembler.py:clean_temp()` | `shutil.rmtree(TEMP_PATH)` deletes all temp files | Can break concurrent requests or crash if files in use |
| **C2** | `index.html` `seekTo()` | No `onloadedmetadata` handler set | Seek may silently fail; race with previous handler |
| **C3** | `index.html` `getGlobalTime()` | Duration mapping jumps when `v.duration` changes | Playhead visibly jumps during playback |
| **C4** | `app.py:_concat_videos()` | Path escaping uses `chr(92)` hack | Paths with special characters may break FFmpeg |

### 🟡 MEDIUM Issues:

| # | File | Issue | Impact |
|---|------|-------|--------|
| **M1** | `app.py` analyze endpoint | Per-clip analysis is sequential, not parallel | Slow for many clips |
| **M2** | `assembler.py` | `-ss` before `-i` gives fast but imprecise seeking | Clip cuts may be 1-2 frames off |
| **M3** | `index.html` audio track | Audio results keyed by `i+1` not by clip ID | Wrong SFX shown on timeline |
| **M4** | `app.py` | Fallback analysis on error creates fake data | Misleading results without clear error indication |
| **M5** | `uploader.py` | ThreadPoolExecutor timeout doesn't cancel upload | Gemini upload continues in background wasting quota |
| **M6** | `config.py` | `VIDEO_COMPRESS_ENABLED = True` hardcoded | No runtime toggle in UI |

### 🟢 LOW Issues:

| # | File | Issue | Impact |
|---|------|-------|--------|
| **L1** | `tagger.py` | File delete called within retry loop | File deleted before retry — subsequent attempts fail |
| **L2** | `analyzer.py` | No temperature/config for creativity control | Gemini may vary significantly between runs |
| **L3** | `index.html` | 150ms interval for playhead update | Slightly janky animation |
| **L4** | `app.py` | `uvicorn.run(reload=True)` in production | Auto-reload not safe for production |

### Bug Detail: C4 — Path Escaping:

```python
# app.py line ~230
lines = [f"file '{str(Path(p).absolute()).replace(chr(92), '/')}'" for p in paths]
```
- `chr(92)` is `\` (backslash)
- Replaces `\` with `/` but doesn't escape single quotes in filenames
- If filename contains `'`, the FFmpeg concat list breaks

---

## 10. Comparison: Current vs Ideal Flow

### Current Flow:

```
Upload → Compress → Gemini Upload → Gemini Analyze → 
Validate JSON → Sequence → Audio Match → (Optionally) Assemble
│                                                    │
└── ALL sequential, PER-CLIP, blocking ──────────────┘
```

### Ideal Flow (Recommended):

```
Upload All Videos (parallel)
    ↓
Compress All (parallel)
    ↓
Gemini Upload All (parallel, batch if possible)
    ↓
Gemini Analyze All (parallel, each independent)
    ↓
Merge Results
    ↓
Validate & Normalize (all at once)
    ↓
Sequence + Audio Match (parallel)
    ↓
Assemble (single FFmpeg pass if possible)
```

### Key Differences:

| Aspect | Current | Ideal |
|--------|---------|-------|
| **Upload** | Sequential per clip | Parallel batch upload |
| **Analysis** | Sequential, each clip separate | Parallel, all at once or batch |
| **Assembly** | 2-pass (cut then concat) | 1-pass with complex filter |
| **Error handling** | Continues on error with fake data | Proper error propagation |
| **Progress tracking** | No server→client progress | WebSocket or SSE progress |
| **Audio matching** | After analysis, blocking | During analysis, pipelined |
| **Cleanup** | Destructive rmtree | Selective file cleanup |

---

## 11. Recommendations

### Immediate Fixes (High Priority):

1. **Fix `clean_temp()`** — Only delete clip_* files, not upload_* files
2. **Fix `seekTo()`** — Always set `v.onloadedmetadata` and clear old handlers
3. **Fix `getGlobalTime()`** — Use stable duration reference, not `v.duration`
4. **Fix audio track key** — Use clip ID, not index `i+1`
5. **Add single-quote escaping** in `_concat_videos()` path builder

### Medium Priority:

6. **Parallelize per-clip analysis** — Use `asyncio.gather()` or thread pool
7. **Add SSE progress stream** — Server pushes analysis progress to client
8. **Improve FFmpeg accuracy** — Use `-ss` after `-i` for clip cutting
9. **Add transition effects** — Crossfade between clips in assembly
10. **Config UI for compression** — Toggle in Settings modal

### Architecture Improvements:

11. **WebSocket for real-time updates** — Replace polling
12. **Job queue** — Use background task queue (Celery/Redis) for long analysis
13. **Proper file lifecycle** — Track temp files and clean up only old/unused ones
14. **Response caching** — Cache analysis results by video hash
15. **Model selection per task** — Use flash for analysis, lite for chat

---

## 📋 Summary Table

| Component | Status | Key Problem |
|-----------|--------|-------------|
| **Video Upload** | ✅ Working | Compression logic good, timeout handling flaky |
| **AI Analysis** | ✅ Working | Sequential per-clip, good retry logic |
| **Prompt Quality** | ✅ Excellent | Very detailed, good schema enforcement |
| **Clip Sequencing** | ✅ Working | Simple and correct |
| **Audio Matching** | ✅ Working | Pure ChromaDB, no Gemini needed |
| **Video Assembly** | ⚠️ Partially | 2-pass works but cleanup is destructive |
| **Frontend Timeline** | ⚠️ Flaky | Sync issues with multiple clips |
| **Playhead/Seeking** | ⚠️ Flaky | `_seekTarget` pattern delays seeking |
| **Best-Segment Flags** | ✅ Working | Correct positions, good visual |
| **Script Chat** | ✅ Working | Gemini JSON commands work |
| **Error Handling** | ⚠️ Mixed | Good retry, but fake fallback data |


---

> **Generated:** 2026-06-16  
> **Project:** `C:/Users/HELLO/Videos/sounds/web`  
> **Note:** Analysis based on current codebase only. No external prompt was provided for comparison.
