"""
Sequencer — Analysis JSON se recommended order extract karo
- Kaam: Gemini ke recommended_order se clip list reorder karo
- Har clip ke best_segment timestamps bhi ready karo (assembler ke liye)
- Simple logic, no AI calls here
"""


def extract_clip_sequence(analysis_json: dict) -> list[dict]:
    """
    Analysis JSON se recommended order ke according clips arrange karo.
    Har clip mein best_segment timestamps add karo.

    Returns: List of clips in recommended order
        [{"id": 1, "start": "00:02", "end": "00:06", "description": "...", ...}, ...]
    """
    print("[SEQUENCER] Extracting clip sequence...")

    clips = analysis_json.get("clips", [])
    recommended_order = analysis_json.get("recommended_order", [])

    if not clips:
        raise ValueError("[SEQUENCER] ❌ No clips found in analysis")

    if not recommended_order:
        raise ValueError("[SEQUENCER] ❌ No recommended_order found in analysis")

    # Create a lookup dict by clip ID (id 1-indexed)
    clips_by_id = {}
    for clip in clips:
        clips_by_id[clip["id"]] = clip

    # Arrange clips in recommended order
    sequenced_clips = []
    for clip_id in recommended_order:
        if clip_id not in clips_by_id:
            print(f"[SEQUENCER] ⚠️ Clip ID {clip_id} not found, skipping")
            continue

        clip = clips_by_id[clip_id]
        # Use best_segment timestamps if available, else full clip
        best = clip.get("best_segment", {})
        if best.get("start") and best.get("end"):
            clip["use_start"] = best["start"]
            clip["use_end"] = best["end"]
        else:
            clip["use_start"] = clip["start"]
            clip["use_end"] = clip["end"]

        sequenced_clips.append(clip)

    print(f"[SEQUENCER] ✅ {len(sequenced_clips)} clips in recommended order")
    for i, clip in enumerate(sequenced_clips):
        print(f"  {i+1}. Clip #{clip['id']} | {clip['use_start']}-{clip['use_end']} | {clip['description'][:60]}...")

    return sequenced_clips
