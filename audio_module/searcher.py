"""
Audio Searcher — Scene description dekar ChromaDB se matching audio dhundhna
- YAHAN GEMINI USE NAHI KARNA — sirf ChromaDB similarity search
- Input: scene_description (string) — Gemini ke clip analysis se aati hai
- Query text = description + mood + scene_type concatenated
- Results: Schema 3 format mein return karo
"""

from chroma_module.db import get_chroma_collection


def search_audio_for_scene(
    clip_description: str,
    mood: str = "",
    scene_type: str = "",
    n_results: int = 3,
) -> list[dict]:
    """
    Scene description ke liye best matching audio segments dhundho.

    Args:
        clip_description: Clip ka visual description (Gemini se aaya)
        mood: Clip ka mood (e.g., "suspenseful")
        scene_type: Clip ka scene type (e.g., "action", "climax")
        n_results: Kitne results chahiye (default 3)

    Returns:
        Schema 3 format:
        [
            {
                "filename": "gunshot_impact.mp3",
                "segment_label": "bullet_hit",
                "start_sec": 2,
                "end_sec": 5,
                "match_score": 0.92,
                "usage_note": "Impact ke baad play karo"
            },
            ...
        ]
    """
    print(f"[SEARCHER] 🔍 Searching audio for: '{clip_description[:60]}...'")

    # Build query text = description + mood + scene_type
    query_parts = [clip_description]
    if mood:
        query_parts.append(mood)
    if scene_type:
        query_parts.append(scene_type)

    query_text = " ".join(query_parts)
    print(f"[SEARCHER] Query: '{query_text[:100]}...'")

    # Get collection and search
    collection = get_chroma_collection()

    results = collection.query(
        query_texts=[query_text],
        n_results=min(n_results, collection.count()),  # Don't exceed available docs
    )

    # Format results as Schema 3
    formatted_results = []

    if not results["ids"] or not results["ids"][0]:
        print("[SEARCHER] ⚠️ No matching audio found")
        return formatted_results

    for i, doc_id in enumerate(results["ids"][0]):
        distance = results["distances"][0][i] if results.get("distances") else 1.0
        metadata = results["metadatas"][0][i] if results.get("metadatas") else {}

        # Match score = 1 - distance (cosine distance to similarity)
        match_score = round(1.0 - distance, 4)

        result = {
            "filename": metadata.get("filename", "unknown"),
            "segment_label": metadata.get("label", "unknown"),
            "start_sec": metadata.get("start_sec", 0),
            "end_sec": metadata.get("end_sec", 0),
            "match_score": match_score,
            "usage_note": _generate_usage_note(metadata, match_score),
            # Deep fields (optional — rich display)
            "literal_subject": metadata.get("literal_subject", ""),
            "genre": metadata.get("genre", ""),
            "acoustic_texture": metadata.get("acoustic_texture", ""),
        }
        formatted_results.append(result)

        print(f"  🎵 {result['filename']} | "
              f"subject: {result['literal_subject']} | "
              f"segment: {result['segment_label']} | "
              f"score: {result['match_score']:.3f} | "
              f"time: {result['start_sec']:.1f}s-{result['end_sec']:.1f}s")

    return formatted_results


def _generate_usage_note(metadata: dict, score: float) -> str:
    """Match score ke hisaab se usage suggestion generate karo."""
    energy = metadata.get("energy", "medium")
    description = metadata.get("description", "")

    if score > 0.9:
        confidence = "Best match — exact scene ke liye perfect"
    elif score > 0.7:
        confidence = "Good match — similar vibe wale scenes pe use karo"
    elif score > 0.5:
        confidence = "Decent match — background layer ke liye theek hai"
    else:
        confidence = "Loose match — soch samajh ke use karo"

    return f"[{energy} energy] {confidence}. {description[:80]}"
