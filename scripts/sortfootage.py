#!/usr/bin/env python3
"""
sortfootage.py — EasyEdits sort-footage core script
github.com/kweesbuilds/easyedits

Handles:
  --scan      Scan a drive for folders containing video files
  --analyse   Extract frames, run LLaVA vision, propose folder structure
  --execute   Copy files to organised structure from approved plan

Usage:
  python sortfootage.py --scan --drive "C"
  python sortfootage.py --analyse --folder "C:\\Videos\\Bali_raw" --trip "Bali June 2025"
  python sortfootage.py --analyse --folder "C:\\Videos\\Bali_raw" --trip "Bali June 2025" --transcribe
  python sortfootage.py --execute --plan "C:\\Videos\\sortfootage_plan.json"
"""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

# ── Constants ────────────────────────────────────────────────────────────────

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".mts", ".m4v", ".3gp", ".wmv"}

OLLAMA_URL = "http://localhost:11434/api/generate"
LLAVA_MODEL = "llava"

VISION_PROMPT = """Look at these frames from a single video clip.
Respond with ONLY a JSON object — no markdown, no explanation, nothing else.

{
  "scene": "2-4 word scene label, lowercase, hyphens not spaces (e.g. beach-sunset, temple-visit, street-food, hotel-lobby, car-drive)",
  "description": "one sentence describing what is happening",
  "time_of_day": "morning | afternoon | evening | night | unknown"
}

Be specific. 'beach' is worse than 'beach-sunset'. 'walking' is worse than 'old-town-walk'.
If you cannot tell, use 'unknown-scene'."""

TRANSCRIPT_STOP_WORDS = {
    "the", "and", "for", "that", "this", "with", "have", "from", "are", "was",
    "were", "been", "being", "into", "through", "during", "before", "after",
    "above", "below", "between", "out", "off", "over", "under", "again",
    "further", "then", "once", "here", "there", "when", "where", "why", "how",
    "all", "both", "each", "few", "more", "most", "other", "some", "such",
    "not", "only", "same", "than", "too", "very", "can", "will", "just",
    "but", "now", "its", "like", "also", "your", "our", "you", "they", "them",
    "their", "what", "which", "who", "about", "get", "got", "going", "come",
    "back", "look", "see", "know", "think", "make", "take", "right", "really",
    "actually", "okay", "yeah", "yes", "hey", "oh", "um", "uh", "gonna",
    "wanna", "gotta", "something", "everything", "nothing", "anything",
}

# Folders to skip when scanning a drive
SKIP_FOLDERS = {
    "windows", "program files", "program files (x86)", "programdata",
    "appdata", "$recycle.bin", "system volume information", "recovery",
    "perflogs", "intel", "amd", "nvidia", "drivers"
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def check_ffmpeg() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def check_ollama() -> bool:
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags")
        with urllib.request.urlopen(req, timeout=3):
            return True
    except Exception:
        return False


def check_faster_whisper() -> bool:
    try:
        from faster_whisper import WhisperModel  # noqa: F401
        return True
    except ImportError:
        return False


def extract_audio(video_path: Path, out_wav: Path):
    """Extract mono 16kHz WAV — format Whisper expects."""
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-ac", "1", "-ar", "16000",
        "-vn", str(out_wav)
    ]
    subprocess.run(cmd, capture_output=True)


def transcribe_audio(wav_path: Path) -> str:
    """Run faster-whisper on a WAV, return full transcript as a single string."""
    from faster_whisper import WhisperModel
    model = WhisperModel("medium", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(wav_path))
    return " ".join(seg.text.strip() for seg in segments)


def extract_keywords(text: str, n: int = 2) -> list[str]:
    """Return top n meaningful keywords from transcript text."""
    if not text.strip():
        return []
    words = re.findall(r"[a-z]+", text.lower())
    filtered = [w for w in words if len(w) >= 4 and w not in TRANSCRIPT_STOP_WORDS]
    if not filtered:
        return []
    top = Counter(filtered).most_common(n)
    return [sanitise(w) for w, _ in top if w]


def get_video_metadata(path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_streams", "-show_format",
        str(path)
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
    except Exception as e:
        return {"error": str(e), "path": str(path), "filename": path.name}

    meta = {"filename": path.name, "path": str(path)}

    # Duration
    try:
        dur = round(float(data["format"]["duration"]))
        meta["duration_sec"] = dur
        meta["duration_label"] = f"{dur // 60}m{dur % 60:02d}s"
    except (KeyError, ValueError):
        meta["duration_sec"] = 0
        meta["duration_label"] = "unknown"

    # File size
    try:
        meta["size_bytes"] = int(data["format"]["size"])
        mb = meta["size_bytes"] / 1_000_000
        meta["size_label"] = f"{mb:.0f} MB" if mb >= 1 else f"{meta['size_bytes'] / 1000:.0f} KB"
    except (KeyError, ValueError):
        meta["size_bytes"] = 0
        meta["size_label"] = "unknown"

    # Creation time
    tags = data.get("format", {}).get("tags", {})
    creation_str = (
        tags.get("creation_time")
        or tags.get("com.apple.quicktime.creationdate")
        or tags.get("date")
    )
    date_source = "embedded"
    created_at = None

    if creation_str:
        for fmt in (
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d"
        ):
            try:
                created_at = datetime.strptime(creation_str[:26], fmt[:len(creation_str[:26])])
                break
            except ValueError:
                continue

    if created_at is None:
        created_at = datetime.fromtimestamp(os.path.getmtime(path))
        date_source = "file-mtime"

    meta["created_at"] = created_at.isoformat()
    meta["date_str"] = created_at.strftime("%Y-%m-%d")
    meta["time_str"] = created_at.strftime("%Y%m%d_%H%M%S")
    meta["date_source"] = date_source

    return meta


def extract_frames(video_path: Path, n_frames: int = 2) -> list[str]:
    """Extract n_frames as base64 JPEGs using FFmpeg."""
    frames_b64 = []
    meta = get_video_metadata(video_path)
    duration = meta.get("duration_sec", 10)

    with tempfile.TemporaryDirectory() as tmpdir:
        for i in range(n_frames):
            offset = max(0, int(duration * (i + 1) / (n_frames + 1)))
            out_path = Path(tmpdir) / f"frame_{i}.jpg"
            cmd = [
                "ffmpeg", "-ss", str(offset),
                "-i", str(video_path),
                "-frames:v", "1",
                "-vf", "scale=512:-1",
                "-q:v", "5",
                "-y", str(out_path)
            ]
            result = subprocess.run(cmd, capture_output=True)
            if result.returncode == 0 and out_path.exists():
                with open(out_path, "rb") as f:
                    frames_b64.append(base64.standard_b64encode(f.read()).decode())

    return frames_b64


def ask_llava(frames_b64: list[str]) -> dict:
    """Send frames to LLaVA via Ollama and get scene JSON."""
    if not frames_b64:
        return {"scene": "unknown-scene", "description": "no frames extracted", "time_of_day": "unknown"}

    payload = json.dumps({
        "model": LLAVA_MODEL,
        "prompt": VISION_PROMPT,
        "images": frames_b64[:2],
        "stream": False,
        "format": "json"
    }).encode()

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
        text = data.get("response", "{}").strip()
        text = re.sub(r"^```[a-z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
        return json.loads(text)
    except Exception as e:
        return {"scene": "unknown-scene", "description": str(e), "time_of_day": "unknown"}


def sanitise(name: str) -> str:
    """Make a string safe for file/folder names."""
    name = name.lower().strip()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[\s_]+", "-", name)
    return name[:40]


def format_size(total_bytes: int) -> str:
    gb = total_bytes / 1_000_000_000
    mb = total_bytes / 1_000_000
    if gb >= 1:
        return f"{gb:.1f} GB"
    return f"{mb:.0f} MB"


# ── Scan mode ─────────────────────────────────────────────────────────────────

def mode_scan(drive: str):
    """Scan a drive for folders containing video files."""
    root = Path(f"{drive}:\\")
    if not root.exists():
        print(json.dumps({"error": f"Drive {drive}: not found"}))
        sys.exit(1)

    results = []

    for dirpath, dirnames, filenames in os.walk(root):
        # Skip system folders
        dirnames[:] = [
            d for d in dirnames
            if d.lower() not in SKIP_FOLDERS
            and not d.startswith(".")
        ]

        video_files = [
            f for f in filenames
            if Path(f).suffix.lower() in VIDEO_EXTENSIONS
        ]

        if video_files:
            total_size = sum(
                os.path.getsize(os.path.join(dirpath, f))
                for f in video_files
                if os.path.exists(os.path.join(dirpath, f))
            )
            results.append({
                "folder": dirpath,
                "clip_count": len(video_files),
                "total_size_bytes": total_size,
                "size_label": format_size(total_size)
            })

        # Stop going too deep (max 6 levels)
        depth = len(Path(dirpath).parts) - len(root.parts)
        if depth >= 6:
            dirnames.clear()

    print(json.dumps(results, indent=2))


# ── Analyse mode ──────────────────────────────────────────────────────────────

def mode_analyse(folder: Path, trip: str, skip_vision: bool = False, transcribe: bool = False):
    """Analyse clips in folder, propose organised structure."""
    if not check_ffmpeg():
        print(json.dumps({"error": "FFmpeg not found. Run: winget install ffmpeg"}))
        sys.exit(1)

    if not skip_vision and not check_ollama():
        print(json.dumps({"error": "Ollama not running. Open a terminal and run: ollama serve"}))
        sys.exit(1)

    if transcribe and not check_faster_whisper():
        print(json.dumps({"error": "faster-whisper not installed. Run: pip install faster-whisper"}))
        sys.exit(1)

    files = sorted([
        f for f in folder.iterdir()
        if f.suffix.lower() in VIDEO_EXTENSIONS
    ])

    if not files:
        print(json.dumps({"error": f"No video files found in {folder}"}))
        sys.exit(1)

    trip_slug = sanitise(trip)
    warned_mtime = False

    # ── Phase 1: metadata + vision for every clip ──────────────────────────────
    raw_clips = []
    for i, vid in enumerate(files, 1):
        print(f"Analysing [{i}/{len(files)}] {vid.name}...", file=sys.stderr)

        meta = get_video_metadata(vid)

        if meta.get("date_source") == "file-mtime" and not warned_mtime:
            print("WARNING: Some clips lack embedded timestamps. Using file-modified time as fallback.", file=sys.stderr)
            warned_mtime = True

        if not skip_vision:
            frames = extract_frames(vid, n_frames=2)
            vision = ask_llava(frames)
        else:
            vision = {"scene": "clip", "description": "vision skipped", "time_of_day": "unknown"}

        raw_clips.append({
            "vid": vid,
            "meta": meta,
            "vision": vision,
            "scene_slug": sanitise(vision.get("scene", "clip")),
            "transcript_keywords": [],
        })

    # ── Phase 2: transcribe clips that share a scene label ─────────────────────
    if transcribe:
        slug_counts = Counter(c["scene_slug"] for c in raw_clips)
        similar_slugs = {slug for slug, count in slug_counts.items() if count > 1}

        for j, clip in enumerate(raw_clips):
            if clip["scene_slug"] not in similar_slugs:
                continue

            vid = clip["vid"]
            print(f"Transcribing [{j + 1}/{len(raw_clips)}] {vid.name} (similar scene)...", file=sys.stderr)

            with tempfile.TemporaryDirectory() as tmpdir:
                wav_path = Path(tmpdir) / "audio.wav"
                extract_audio(vid, wav_path)
                if wav_path.exists() and wav_path.stat().st_size > 0:
                    text = transcribe_audio(wav_path)
                    keywords = extract_keywords(text)
                    clip["transcript_keywords"] = keywords
                    if keywords:
                        clip["scene_slug"] = clip["scene_slug"] + "-" + "-".join(keywords)

    # ── Phase 3: build final plan ───────────────────────────────────────────────
    plan = []
    for clip in raw_clips:
        vid = clip["vid"]
        meta = clip["meta"]
        scene_slug = clip["scene_slug"]
        description = clip["vision"].get("description", "")
        date_str = meta.get("date_str", "unknown-date")
        time_str = meta.get("time_str", "00000000_000000")
        duration_label = meta.get("duration_label", "0s")
        ext = vid.suffix.lower()

        new_filename = f"{time_str}_{scene_slug}_{duration_label}{ext}"
        dest_rel = Path(trip_slug) / date_str / scene_slug / new_filename

        plan.append({
            "source": str(vid),
            "filename": vid.name,
            "dest_rel": str(dest_rel),
            "trip_slug": trip_slug,
            "date_str": date_str,
            "scene_slug": scene_slug,
            "new_filename": new_filename,
            "description": description,
            "duration_label": duration_label,
            "date_source": meta.get("date_source", "unknown"),
            "size_label": meta.get("size_label", ""),
            "transcript_keywords": clip["transcript_keywords"],
        })

    print(json.dumps({
        "trip": trip,
        "trip_slug": trip_slug,
        "folder": str(folder),
        "clips": plan
    }, indent=2))


# ── Execute mode ──────────────────────────────────────────────────────────────

def mode_execute(plan_path: Path):
    """Copy files to organised structure. Originals untouched."""
    with open(plan_path) as f:
        plan = json.load(f)

    output_base = Path(plan["output_base"])
    clips = plan["clips"]
    copied = 0
    skipped = 0

    for entry in clips:
        if entry.get("skip"):
            skipped += 1
            continue

        source = Path(entry["source"])
        dest = output_base / entry["dest_rel"]

        if not source.exists():
            print(f"[skip] Source not found: {source}", file=sys.stderr)
            skipped += 1
            continue

        dest.parent.mkdir(parents=True, exist_ok=True)

        # Handle filename collisions
        final_dest = dest
        counter = 1
        while final_dest.exists():
            stem = dest.stem
            final_dest = dest.parent / f"{stem}_{counter}{dest.suffix}"
            counter += 1

        shutil.copy2(source, final_dest)
        print(f"[ok] {source.name} -> {final_dest.relative_to(output_base)}", file=sys.stderr)
        copied += 1

    print(json.dumps({
        "status": "ok",
        "copied": copied,
        "skipped": skipped,
        "output": str(output_base)
    }))


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="sortfootage.py — EasyEdits footage organiser")
    parser.add_argument("--scan",         action="store_true")
    parser.add_argument("--analyse",      action="store_true")
    parser.add_argument("--execute",      action="store_true")
    parser.add_argument("--drive",        default="C")
    parser.add_argument("--folder",       default="")
    parser.add_argument("--trip",         default="My Trip")
    parser.add_argument("--plan",         default="")
    parser.add_argument("--skip-vision",  action="store_true")
    parser.add_argument("--transcribe",   action="store_true")
    args = parser.parse_args()

    if args.scan:
        mode_scan(args.drive)

    elif args.analyse:
        folder = Path(args.folder)
        if not folder.exists():
            print(json.dumps({"error": f"Folder not found: {folder}"}))
            sys.exit(1)
        mode_analyse(folder, args.trip, skip_vision=args.skip_vision, transcribe=args.transcribe)

    elif args.execute:
        plan_path = Path(args.plan)
        if not plan_path.exists():
            print(json.dumps({"error": f"Plan file not found: {plan_path}"}))
            sys.exit(1)
        mode_execute(plan_path)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
