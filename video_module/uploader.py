"""
Video Uploader — Gemini File API pe video upload karna
- google-genai (new SDK) use karo: from google import genai
- Upload se PEHLE video compress karo (FFmpeg) — token bachao, speed badhao
- client.files.upload(file=path) se upload karo
- File ACTIVE hone tak wait karo (polling, 2 sec interval, max 120 sec)
- Return: file object (file.name aur file.uri chahiye)
"""

import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from google import genai
from google.genai.errors import ClientError
from config import (
    MAX_RETRY,
    VIDEO_COMPRESS_ENABLED,
    VIDEO_MAX_WIDTH,
    VIDEO_MAX_HEIGHT,
    VIDEO_FPS,
    VIDEO_BITRATE,
    VIDEO_AUDIO_BITRATE,
    VIDEO_CRF,
    VIDEO_COMPRESSED_DIR,
    VIDEO_UPLOAD_TIMEOUT,
)


def get_client():
    """Shared Gemini client banata hai. API key config se leta hai."""
    from config import GEMINI_API_KEY, GEMINI_MODEL, reload_env
    # Reload .env to pick up runtime changes (sidebar key input)
    reload_env()
    from config import GEMINI_API_KEY as api_key, GEMINI_MODEL as model
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "❌ GEMINI_API_KEY not set!\n"
            "   Add your real key to .env file OR enter it in the sidebar.\n"
            "   Get free key: https://aistudio.google.com/apikey"
        )
    print(f"[CLIENT] Using model: {model} | key: {api_key[:8]}...{api_key[-4:]}")
    return genai.Client(api_key=api_key)


def compress_video(input_path: str) -> str:
    """
    Video ko AI upload ke liye compress karo.
    - Resolution 720p max pe scale
    - Bitrate reduce karo (800k video, 64k audio)
    - CRF 28 = decent quality with small size
    - FPS 24 pe limit
    - Fast preset for speed

    Returns: compressed file path
    """
    os.makedirs(VIDEO_COMPRESSED_DIR, exist_ok=True)
    if not shutil.which("ffmpeg"):
        print("[COMPRESS] ⚠️ FFmpeg not found. Skipping compression and uploading original file.")
        return input_path

    filename = os.path.basename(input_path)
    name_without_ext, ext = os.path.splitext(filename)
    output_path = os.path.join(VIDEO_COMPRESSED_DIR, f"{name_without_ext}_compressed.mp4")

    original_size_mb = os.path.getsize(input_path) / (1024 * 1024)
    print(f"[COMPRESS] Original: {original_size_mb:.1f} MB → Compressing...")

    if original_size_mb < 15:
        print("[COMPRESS] File is small enough to preserve quality. Skipping compression.")
        return input_path

    # FFmpeg two-pass scale: max_width x max_height, keep aspect ratio
    vf_filter = f"scale='min({VIDEO_MAX_WIDTH},iw)':'min({VIDEO_MAX_HEIGHT},ih)':force_original_aspect_ratio=decrease,fps={VIDEO_FPS}"

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf", vf_filter,
        "-c:v", "libx264",
        "-crf", str(VIDEO_CRF),
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", VIDEO_AUDIO_BITRATE,
        "-ac", "1",               # Mono audio (speech ke liye enough)
        "-ar", "22050",           # Sample rate reduce
        "-movflags", "+faststart",
        output_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[COMPRESS] ⚠️ FFmpeg error: {result.stderr[-300:]}")
        print(f"[COMPRESS] Uploading original file instead...")
        return input_path

    if not os.path.exists(output_path):
        print("[COMPRESS] ⚠️ Compressed file not created. Uploading original file instead.")
        return input_path

    compressed_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    reduction = (1 - compressed_size_mb / original_size_mb) * 100

    if compressed_size_mb >= original_size_mb * 0.99:
        print("[COMPRESS] ⚠️ Compression did not reduce size meaningfully. Keeping original file.")
        os.remove(output_path)
        return input_path

    if compressed_size_mb <= original_size_mb * 0.35:
        print("[COMPRESS] ⚠️ Compression was too aggressive and may remove details. Keeping original file.")
        os.remove(output_path)
        return input_path

    print(f"[COMPRESS] ✅ Compressed: {compressed_size_mb:.1f} MB ({reduction:.0f}% smaller)")
    return output_path


def upload_video(video_path: str, compress: bool = True):
    """
    Video file ko Gemini File API pe upload karo.

    Args:
        video_path: Original video ka path
        compress: Pehle compress kare? (default True — token/speed ke liye)

    Returns:
        tuple: (file_object, upload_path_used)
    """
    # Step 0: Compress if enabled
    upload_path = video_path
    if compress and VIDEO_COMPRESS_ENABLED:
        upload_path = compress_video(video_path)

    print(f"[UPLOADER] Uploading video: {upload_path}")
    client = get_client()

    def _do_upload():
        return client.files.upload(file=upload_path)

    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_do_upload)
            video_file = future.result(timeout=VIDEO_UPLOAD_TIMEOUT)
    except FutureTimeoutError:
        raise TimeoutError(
            f"[UPLOADER] Upload timed out after {VIDEO_UPLOAD_TIMEOUT} seconds. "
            "Check your network and try again."
        )
    except ClientError as e:
        status = getattr(e, "status_code", None)
        if status == 403:
            raise PermissionError(
                "[UPLOADER] Gemini file upload denied: Your project does not have upload access. "
                "Please check your Gemini project permissions or contact support."
            ) from e
        raise

    print(f"[UPLOADER] File uploaded. Name: {video_file.name}, State: {video_file.state}")

    # Step 2: Wait for processing (poll every 2 sec, max 180 sec)
    waited = 0
    while video_file.state == "PROCESSING":
        print(f"[UPLOADER] Processing... ({waited}s elapsed)")
        time.sleep(2)
        waited += 2
        video_file = client.files.get(name=video_file.name)

        if waited >= 180:
            raise TimeoutError("[UPLOADER] Video processing took more than 180 seconds. Aborting.")

    # Step 3: Check final state
    if video_file.state == "FAILED":
        raise ValueError(f"[UPLOADER] Video upload FAILED. State: {video_file.state}")

    print(f"[UPLOADER] ✅ Video ready! URI: {video_file.uri}")
    return video_file, upload_path
