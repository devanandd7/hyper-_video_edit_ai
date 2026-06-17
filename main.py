"""
🎬 AI Video Editor — CLI Entry Point
Commands:
  seed-audio        → Audio library ko ChromaDB mein seed karo (ek baar)
  analyze-video     → Video analyze karo + final output banao

Usage:
  python main.py seed-audio
  python main.py analyze-video --input video.mp4 --mode suggest
  python main.py analyze-video --input video1.mp4 video2.mp4 --mode auto
  python main.py analyze-video --input *.mp4 --mode auto --no-compress
"""

import argparse
import io
import os
import sys

# Fix Windows terminal emoji encoding issue
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


def cmd_seed_audio():
    """Seed audio library into ChromaDB (one-time setup)."""
    print("\n" + "="*60)
    print("  🎵 AUDIO LIBRARY SEEDING")
    print("="*60)
    print("  Yeh command audio_library/ folder ke saare sound effect")
    print("  files ko Gemini se analyze karke ChromaDB mein store karegi.")
    print("  Isse baad mein video clips ke liye auto audio matching ho sakegi.")
    print("="*60 + "\n")

    from audio_module.seeder import seed_audio_library
    seed_audio_library()


def _process_one_video(input_path: str, mode: str, compress: bool) -> dict:
    """Ek single video ko upload → analyze → sequence → audio match karo."""
    fname = os.path.basename(input_path)

    # Step 1: Upload video to Gemini (with compression if enabled)
    from video_module.uploader import upload_video
    video_file, upload_path = upload_video(input_path, compress=compress)

    if upload_path != input_path:
        compressed_mb = os.path.getsize(upload_path) / (1024 * 1024)
        print(f"  📦 Compressed: {compressed_mb:.1f} MB")

    # Step 2: Analyze video with Gemini
    from video_module.analyzer import analyze_video
    analysis = analyze_video(video_file)

    # Step 3: Extract recommended sequence
    from video_module.sequencer import extract_clip_sequence
    sequenced_clips = extract_clip_sequence(analysis)

    # Print analysis summary
    print("\n" + "-"*60)
    print("📊 ANALYSIS SUMMARY")
    print("-"*60)
    print(f"  Total Clips:       {analysis['total_clips']}")
    print(f"  Sequence Score:    {analysis['current_sequence_score']}/10")
    print(f"  Recommended Order: {analysis['recommended_order']}")
    print(f"  Reasoning:         {analysis['recommended_order_reasoning']}")

    if analysis.get("sequence_issues"):
        print("\n  ⚠️ Sequence Issues:")
        for issue in analysis["sequence_issues"]:
            print(f"    - {issue}")

    print("\n  📋 Clips in Recommended Order:")
    for i, clip in enumerate(sequenced_clips):
        print(f"    {i+1}. [Clip #{clip['id']}] "
              f"({clip['use_start']} → {clip['use_end']}) "
              f"| {clip['scene_type']} | {clip['mood']}")
        print(f"       {clip['description'][:80]}")

    # Step 4: Search audio for each clip (if DB has data)
    print("\n" + "-"*60)
    print("🔊 AUDIO MATCHING (ChromaDB)")
    print("-"*60)

    try:
        from audio_module.searcher import search_audio_for_scene
        from chroma_module.db import get_chroma_collection

        collection = get_chroma_collection()
        if collection.count() > 0:
            for clip in sequenced_clips:
                results = search_audio_for_scene(
                    clip_description=clip["description"],
                    mood=clip.get("mood", ""),
                    scene_type=clip.get("scene_type", ""),
                    n_results=2,
                )
                if results:
                    best = results[0]
                    print(f"  Clip #{clip['id']}: 🎵 {best['filename']} "
                          f"→ {best['segment_label']} (score: {best['match_score']:.3f})")
                else:
                    print(f"  Clip #{clip['id']}: ❌ No matching audio found")
        else:
            print("  ⚠️ ChromaDB khali hai. Pehle 'python main.py seed-audio' chalao.")
    except Exception as e:
        print(f"  ⚠️ Audio search skipped: {e}")

    # Step 5: Assemble final video (auto mode only)
    final_path = None
    if mode == "auto":
        print("\n" + "-"*60)
        print("🎥 ASSEMBLING FINAL VIDEO")
        print("-"*60)

        from video_module.assembler import assemble_video
        final_path = assemble_video(input_path, sequenced_clips)

        print(f"\n  ✅ Final video: {os.path.abspath(final_path)}")

    return {
        "analysis": analysis,
        "final_path": final_path,
        "filename": fname,
    }


def cmd_analyze_video(input_paths: list, mode: str, no_compress: bool = False):
    """Analyze video(s) and optionally assemble final output."""
    compress = not no_compress

    print("\n" + "="*60)
    print("  🎬 VIDEO ANALYSIS PIPELINE")
    print("="*60)
    print(f"  Videos:  {len(input_paths)} file(s)")
    print(f"  Mode:    {mode}")
    print(f"  Compress: {'ON ✅' if compress else 'OFF ❌'}")
    print("="*60 + "\n")

    # Validate all input files
    for path in input_paths:
        if not os.path.exists(path):
            print(f"❌ ERROR: Video file not found: {path}")
            sys.exit(1)

    all_results = []

    for vidx, input_path in enumerate(input_paths):
        print(f"\n{'='*60}")
        print(f"  [{vidx+1}/{len(input_paths)}] Processing: {os.path.basename(input_path)}")
        print(f"{'='*60}")

        try:
            result = _process_one_video(input_path, mode, compress)
            all_results.append(result)
        except Exception as e:
            print(f"❌ ERROR processing {os.path.basename(input_path)}: {e}")
            import traceback
            traceback.print_exc()

    # Final summary
    print("\n" + "="*60)
    print(f"  ✅ BATCH COMPLETE — {len(all_results)}/{len(input_paths)} processed")
    print("="*60)

    for result in all_results:
        a = result["analysis"]
        print(f"  🎬 {result['filename']}: {a['total_clips']} clips, score {a['current_sequence_score']}/10")
        if result["final_path"]:
            print(f"     📁 {os.path.abspath(result['final_path'])}")

    if mode == "suggest":
        paths_str = " ".join(input_paths)
        print(f"\n  💡 To assemble: python main.py analyze-video --input {paths_str} --mode auto")
    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="🎬 AI Video Editor — Gemini-powered clip sequencing & audio matching",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py seed-audio
  python main.py analyze-video --input myvideo.mp4 --mode suggest
  python main.py analyze-video --input myvideo.mp4 --mode auto
  python main.py analyze-video --input vid1.mp4 vid2.mp4 --mode auto
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # seed-audio command
    subparsers.add_parser(
        "seed-audio",
        help="Audio library ko analyze karke ChromaDB mein store karo (ek baar)",
    )

    # analyze-video command
    analyze_parser = subparsers.add_parser(
        "analyze-video",
        help="Video analyze karo aur final video banao (multiple files allowed)",
    )
    analyze_parser.add_argument(
        "--input", "-i",
        nargs="+",
        required=True,
        help="Input video file(s) ka path (multiple allowed)",
    )
    analyze_parser.add_argument(
        "--mode", "-m",
        choices=["suggest", "auto"],
        default="suggest",
        help="suggest = sirf analysis dikhao | auto = final video bhi banao",
    )
    analyze_parser.add_argument(
        "--no-compress",
        action="store_true",
        help="Video compression OFF karo (upload se pehle compress nahi hoga)",
    )

    args = parser.parse_args()

    if args.command == "seed-audio":
        cmd_seed_audio()
    elif args.command == "analyze-video":
        cmd_analyze_video(args.input, args.mode, args.no_compress)
    else:
        parser.print_help()
        print("\n❌ Please specify a command: seed-audio or analyze-video")


if __name__ == "__main__":
    main()
