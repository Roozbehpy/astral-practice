"""Offer every audio file in audio/ in the Mini App, grouped by folder.

Each folder in audio/ (guide, Imagination, Prayers, Quran, Mantras,
Background, or any new one) becomes one group in the Mini App's combo boxes.
Tracks are named by their path under audio/, e.g. "Mantras/Mantra LA RA (5 min).mp3".

Writes docs/audio-manifest.json, then makes the 20-second previews
(scripts/make_previews.py). Run it after adding, moving or renaming files:

  .venv/bin/python scripts/sync_audio.py
"""
import json
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
MANIFEST = os.path.join(BASE_DIR, "docs", "audio-manifest.json")
AUDIO_EXTENSIONS = (".mp3", ".m4a", ".wav", ".ogg")
# Groups come first in this order; any other folder follows alphabetically.
GROUP_ORDER = ["guide", "Imagination", "Prayers", "Quran", "Mantras", "Background"]
MAX_TRACKS = 8


def duration(path: str) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    )
    return round(float(result.stdout.strip()), 3)


def group_key(group: str) -> tuple:
    return (GROUP_ORDER.index(group), "") if group in GROUP_ORDER else (len(GROUP_ORDER), group.lower())


def main() -> None:
    tracks = []
    for root, dirs, files in os.walk(AUDIO_DIR):
        dirs[:] = [d for d in dirs if not d.startswith(".")]  # skips .cache and .tts-cache
        for filename in files:
            if filename.startswith(".") or not filename.lower().endswith(AUDIO_EXTENSIONS):
                continue
            path = os.path.join(root, filename)
            name = os.path.relpath(path, AUDIO_DIR).replace(os.sep, "/")
            # The top folder is the group; files directly in audio/ go to "Other".
            group = name.split("/")[0] if "/" in name else "Other"
            tracks.append({
                "name": name,
                "title": os.path.splitext(filename)[0],
                "duration": duration(path),
                "group": group,
            })
    tracks.sort(key=lambda t: (group_key(t["group"]), t["name"].lower()))
    groups = sorted({t["group"] for t in tracks}, key=group_key)
    with open(MANIFEST, "w", encoding="utf-8") as file:
        json.dump({"groups": groups, "tracks": tracks, "maxTracks": MAX_TRACKS}, file, ensure_ascii=False, indent=2)
        file.write("\n")
    for group in groups:
        print(f"{group}: {sum(t['group'] == group for t in tracks)} tracks")
    subprocess.run([sys.executable, os.path.join(BASE_DIR, "scripts", "make_previews.py")], check=True)


if __name__ == "__main__":
    main()
